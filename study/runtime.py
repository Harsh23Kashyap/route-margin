"""CPU adapter around the pinned simulator; no training or search modifications."""
import copy
import hashlib
import json
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / 'upstream'
sys.path[:0] = [str(UPSTREAM / 'build-cpu-py311'), str(UPSTREAM / 'scripts'),
                 str(UPSTREAM / 'obby-dsl'), str(UPSTREAM / 'train_src')]
pkg = types.ModuleType('madrona_scripts')
pkg.__path__ = [str(UPSTREAM / 'scripts')]
sys.modules['madrona_scripts'] = pkg
import numpy as np
import torch
import madrona_puzzle_bench as engine
from generateLevels import jsonDescriptionsToTensor
from policy import setup_obs, make_policy


def seed_for(*parts):
    return int.from_bytes(hashlib.sha256('|'.join(map(str, parts)).encode()).digest()[:4], 'big')


def make_sim(worlds, seed):
    return engine.SimManager(
        exec_mode=engine.madrona.ExecMode.CPU, gpu_id=0, num_worlds=worlds,
        rand_seed=seed, sim_flags=int(engine.SimFlags.Default | engine.SimFlags.NoActionDelay |
                                    engine.SimFlags.DisableStepObs),
        reward_mode=engine.RewardMode.Dense1, episode_len=3000,
        levels_per_episode=1, button_width=1.3, door_width=20 / 3,
        reward_per_dist=.05, slack_reward=-.005, enable_batch_renderer=False)


def load_level(sim, level, first=False):
    levels = sim.json_level_descriptions_tensor().to_torch()
    encoded = jsonDescriptionsToTensor((1, *levels.shape[1:]), [json.dumps(copy.deepcopy(level))])
    levels[0] = encoded[0]
    if first:
        sim.init()
    sim.json_index_tensor().to_torch().zero_()
    sim.checkpoint_reset_tensor().to_torch().zero_()
    sim.reset_tensor().to_torch().fill_(1)
    sim.action_tensor().to_torch().zero_()
    sim.step()
    return sim.checkpoint_tensor().to_torch().clone()


def restore(sim, checkpoint):
    sim.action_tensor().to_torch().zero_()
    sim.reset_tensor().to_torch().zero_()
    sim.checkpoint_tensor().to_torch()[:] = checkpoint
    sim.checkpoint_reset_tensor().to_torch().fill_(1)
    sim.step()


def load_policy(sim):
    obs, width = setup_obs(sim, sim.enum_counts_tensor().to_torch(), False)
    assert width == 836, width
    path = UPSTREAM / 'ckpts/policy.pth'
    assert hashlib.md5(path.read_bytes()).hexdigest() == '5b1c859f85c9abad35c79a988bc36f3a'
    policy = make_policy(width, None, 256, False, [2, 8, 3, 2])
    weights = torch.load(path, map_location='cpu', weights_only=True)['policy']
    policy.load_state_dict(weights, strict=True)
    policy.eval()
    return policy, obs


def limited_jumps(value):
    # Exact convention in upstream go_explore_search_solvable.py.
    return value if 0 < value < 10 else None
