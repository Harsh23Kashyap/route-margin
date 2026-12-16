"""One prospective pass. Existing output directories cannot be reused."""
import argparse
import gzip
import hashlib
import json
import os
import time
import traceback
from pathlib import Path
from runtime import ROOT, UPSTREAM, torch, np, seed_for, make_sim, load_level, restore, load_policy, limited_jumps

CANDIDATES = 8
SCREEN = 8
HELDOUT = 16
LOSS = .02


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def candidate_pool(sim, policy, obs, steps, jump_cap, seed):
    torch.manual_seed(seed)
    actions = sim.action_tensor().to_torch()
    done = sim.done_tensor().to_torch()
    success = sim.success_tensor().to_torch()
    jumped = sim.agent_jump_performed_tensor().to_torch()
    position = sim.agent_pos_tensor().to_torch()
    jumps = np.zeros(CANDIDATES, dtype=np.int32)
    active = np.ones(CANDIDATES, dtype=bool)
    records = [{'id':i, 'valid_success':False, 'event':'step_cap', 'actions':[],
                'positions':[], 'jumps':0} for i in range(CANDIDATES)]
    with torch.inference_mode():
        for t in range(steps):
            dist, _, _ = policy([], *obs)
            proposed, _ = dist.sample_out()
            actions[:] = proposed.int()
            for i in range(CANDIDATES):
                if not active[i]:
                    actions[i].zero_()
                elif jump_cap is not None and jumps[i] >= jump_cap:
                    actions[i,3] = 0
            applied = actions.clone().numpy().copy()
            sim.step()
            p = position.clone().numpy().copy()
            for i in np.flatnonzero(active):
                r = records[i]
                r['actions'].append(applied[i].tolist())
                r['positions'].append([float(v) if np.isfinite(v) else None for v in p[i]])
                jumps[i] += int(jumped[i,0])
                r['jumps'] = int(jumps[i])
                finite = bool(np.isfinite(p[i]).all())
                if success[i,0] or done[i,0] or not finite:
                    r['event'] = 'success' if success[i,0] and finite else ('nonfinite' if not finite else 'terminal_failure')
                    r['valid_success'] = r['event'] == 'success' and (jump_cap is None or jumps[i] <= jump_cap)
                    active[i] = False
            if not active.any():
                break
    for r in records:
        r['length'] = len(r['actions'])
    return records, t + 1


def replay(sim, checkpoint, record, steps, jump_cap, query_id):
    # Lane0 is exact replay; lanes1..8 screen, lanes9..24 held-out.
    lanes = 1 + SCREEN + HELDOUT
    restore(sim, checkpoint)
    actions = sim.action_tensor().to_torch()
    masks = np.zeros((lanes, steps), dtype=bool)
    for lane in range(1, lanes):
        group = 'screen' if lane <= SCREEN else 'heldout'
        trial = lane - 1 if lane <= SCREEN else lane - 1 - SCREEN
        masks[lane] = np.random.default_rng(seed_for('action-loss-v1',query_id,group,trial)).random(steps) < LOSS
    active = np.ones(lanes, dtype=bool)
    jumps = np.zeros(lanes,dtype=np.int32)
    outcomes = [{'lane':i,'group':'nominal' if i == 0 else ('screen' if i <= SCREEN else 'heldout'),
                 'success':False,'event':'step_cap','event_step':steps,'jumps':0,'loss_steps':np.flatnonzero(masks[i]).tolist()}
                for i in range(lanes)]
    positions = []
    sequence = np.asarray(record['actions'],dtype=np.int32)
    for t in range(steps):
        actions.zero_()
        if t < len(sequence):
            actions[:] = torch.from_numpy(sequence[t].copy())
        for lane in range(lanes):
            if not active[lane] or masks[lane,t]:
                actions[lane].zero_()
            elif jump_cap is not None and jumps[lane] >= jump_cap:
                actions[lane,3] = 0
        sim.step()
        pos = sim.agent_pos_tensor().to_torch().clone().numpy().copy()
        positions.append([[float(v) if np.isfinite(v) else None for v in row] for row in pos])
        jumped = sim.agent_jump_performed_tensor().to_torch()
        succeeded = sim.success_tensor().to_torch()
        done = sim.done_tensor().to_torch()
        for lane in np.flatnonzero(active):
            jumps[lane] += int(jumped[lane,0])
            o = outcomes[lane]
            o['jumps'] = int(jumps[lane])
            finite = bool(np.isfinite(pos[lane]).all())
            if succeeded[lane,0] or done[lane,0] or not finite:
                o['success'] = bool(succeeded[lane,0]) and finite and (jump_cap is None or jumps[lane] <= jump_cap)
                o['event'] = 'success' if o['success'] else ('nonfinite' if not finite else 'terminal_failure')
                o['event_step'] = t + 1
                active[lane] = False
        if not active.any():
            break
    return {'candidate_id':record['id'],'outcomes':outcomes,'positions':positions,'batch_steps':t+1}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    out=Path(args.output)
    out.mkdir(parents=True,exist_ok=False)
    torch.set_num_threads(2)
    inventory=json.loads((ROOT/'QUERY_INPUT_INVENTORY.json').read_text())
    freeze=json.loads((ROOT/'STUDY_FREEZE.json').read_text())
    for rel,expected in freeze['files'].items():
        assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==expected, rel
    write_json(out/'started.json',{'freeze_sha256':hashlib.sha256((ROOT/'STUDY_FREEZE.json').read_bytes()).hexdigest(),
                                 'query_count':56,'new_mail_sent':False,'time_unix':time.time()})
    total_start=time.monotonic()
    states=[]
    sim=make_sim(CANDIDATES,4242001)
    replay_sim=make_sim(25,4242002)
    for index,item in enumerate(inventory['queries']):
        query_id=item['path']
        start=time.monotonic()
        result={'query':query_id,'family':item['family'],'state':'incomplete','replays':[]}
        try:
            path=UPSTREAM/query_id
            assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']
            data=json.loads(path.read_text())
            steps=item['max_traj_steps']
            cap=limited_jumps(item['max_traj_jumps'])
            starts=load_level(sim,data['level_json'],first=index == 0)
            policy,obs=load_policy(sim)
            candidates,batch_steps=candidate_pool(sim,policy,obs,steps,cap,seed_for('candidate-actions',query_id))
            result.update({'candidates':candidates,'candidate_batch_steps':batch_steps,'step_cap':steps,'jump_cap':cap})
            np.save(out/f'{index:02}-starts.npy',starts.numpy(),allow_pickle=False)
            load_level(replay_sim,data['level_json'],first=index == 0)
            for candidate in candidates:
                if candidate['valid_success']:
                    result['replays'].append(replay(replay_sim,starts[candidate['id']],candidate,steps,cap,query_id))
            result['state']='complete' if all(x['outcomes'][0]['success'] for x in result['replays']) else 'replay_gate_failed'
            del obs,policy,starts
        except Exception:
            result['error']=traceback.format_exc()
        result['elapsed_seconds']=time.monotonic()-start
        with gzip.open(out/f'{index:02}-query.json.gz','wt') as f:
            json.dump(result,f,allow_nan=False)
        states.append({'query':query_id,'state':result['state']})
        # Progress only; do not print outcomes during collection.
        print(json.dumps({'completed_query_jobs':index+1,'of':56}),flush=True)
        if time.monotonic()-total_start > 14400:
            break
    write_json(out/'terminal.json',{'states':states,'attempted':len(states),'expected':56,
                                  'all_complete':len(states)==56 and all(x['state']=='complete' for x in states),
                                  'elapsed_seconds':time.monotonic()-total_start})

if __name__=='__main__':
    main()
