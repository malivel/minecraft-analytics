import random
from collections import Counter
from datetime import datetime

from generator.config import get_settings
from generator.generation.anomalies import AnomalyPolicy
from generator.generation.events import EventGenerator

s = get_settings().generator
rng = random.Random(s.seed)
policy = AnomalyPolicy(s.xray_probability, s.dupe_probability, s.anomaly_strength, rng)
gen = EventGenerator(list(range(1, 201)), s.batch_size, rng, policy)
now = datetime(2026, 12, 1, 21, 0, 0)

blocks, inv = [], []
for _ in range(600):
    b, i = gen.generate_batch(now)
    blocks += b
    inv += i

xray = [e for e in blocks if e.is_anomaly]
dupes = [e for e in inv if e.is_anomaly]
print("block events:", len(blocks), "xray:", len(xray))
print("inventory events:", len(inv), "dupe:", len(dupes))
print("xray players:", Counter(e.player_id for e in xray).most_common(5))
print("xray max y:", max(e.y_coord for e in xray))
print("xray blocks:", Counter(e.block_id for e in xray))
print("dupe:", Counter((e.change_reason.value, e.item_id) for e in dupes))
