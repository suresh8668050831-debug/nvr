"""Lab 09 - direct detector truth on real frames.

Runs the same TFLite model the Frigate CPU detector uses on still frames taken
from the replay clips. Run inside the frigate container:
    docker exec frigate python3 /config/lab09_model_check.py
"""

import glob
import json

import cv2
from tflite_runtime.interpreter import Interpreter

labels = {}
for line in open("/config/labelmap.txt"):
    parts = line.strip().split("  ", 1)
    if len(parts) == 2:
        labels[int(parts[0])] = parts[1].strip()

interp = Interpreter("/config/model_cache/cpu_model.tflite", num_threads=3)
interp.allocate_tensors()
inp = interp.get_input_details()[0]
outs = interp.get_output_details()

print("Lab 09 - direct model replay on real frames")
print("model: /config/model_cache/cpu_model.tflite  input", inp["shape"],
      "dtype", inp["dtype"].__name__)
print("live object threshold: 0.5")
print()

rows = []
for path in sorted(glob.glob("/config/frame_*.jpg")):
    img = cv2.imread(path)
    if img is None:
        continue
    tensor = cv2.resize(img, (320, 320)).astype("uint8")[None]
    interp.set_tensor(inp["index"], tensor)
    interp.invoke()
    boxes, classes, scores, count = [interp.get_tensor(o["index"]) for o in outs]
    dets = []
    for i in range(int(count[0])):
        dets.append([
            labels.get(int(classes[0][i]), str(int(classes[0][i]))),
            float(scores[0][i]),
            [round(float(v), 3) for v in boxes[0][i]],
        ])
    dets.sort(key=lambda d: -d[1])
    top = dets[:6]
    name = path.split("/")[-1]
    expect = "dog" if name.startswith("frame_dog") else "person"
    hit = any(d[0] == expect and d[1] >= 0.5 for d in dets)
    status = f"{expect.upper()} ABOVE 0.5" if hit else f"NO {expect} >= 0.5"
    print(name, "->", status)
    for label, score, box in top:
        print("   ", label, round(score, 3), "box", box)
    rows.append({
        "frame": name,
        "expected": expect,
        "status": status,
        "detections": [{"label": l, "score": round(s, 3), "box": b} for l, s, b in top],
    })
    print()

with open("/config/m09_model_frames.json", "w") as fh:
    json.dump(rows, fh, indent=2)
print("wrote", len(rows), "frame results to /config/m09_model_frames.json")
