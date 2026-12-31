import json
from pathlib import Path
import pymupdf

ROOT = Path(__file__).parent
PDF = ROOT / "Kestrel.pdf"
LABELS = ROOT / "labels.json"
FACTS = [
    ("Harbor workshop", "workshop capacity", "42 seats", "opening month", "March", "facilitator", "Nia Reed"),
    ("Moss exhibit", "exhibit budget", "730 credits", "gallery number", "14", "curator", "Dev Hale"),
    ("River shuttle", "shuttle color", "amber", "departure time", "08:25", "pier name", "South Jetty"),
    ("Orchid lab", "lab temperature", "22 degrees", "humidity target", "68 percent", "research lead", "Ari Quill"),
    ("Cedar library", "loan duration", "17 days", "archive code", "CL-52", "shelf count", "83"),
    ("Aurora roof", "panel count", "54", "battery capacity", "230 kWh", "inspector", "Ivy Sol"),
    ("Slate market", "stall fee", "27 credits", "market day", "Tuesday", "vendor limit", "61"),
    ("Finch trail", "trail length", "9 kilometers", "marker color", "teal", "trailhead", "Briar Bend"),
    ("Pebble cafe", "signature drink", "plum tea", "closing time", "19:10", "manager", "Uma Gray"),
    ("Willow theater", "ticket price", "18 credits", "stage width", "11 meters", "director", "Bo Lynn"),
]


def build():
    labels = []
    with pymupdf.open() as doc:
        for n, (name, *fields) in enumerate(FACTS, 1):
            page = doc.new_page(width=480, height=600)
            page.draw_rect((0, 0, 480, 125), fill=(.08,.21,.23))
            page.insert_text((34,45), f"KESTREL    /    DISTRICT NOTES      +      {n:02}", color=(.6,.94,.8))
            page.insert_text((34,92), name, fontsize=26, color=(1,1,1))
            for i, (key, value) in enumerate(zip(fields[::2], fields[1::2])):
                sentence = f"The {name} {key} is {value}."
                page.insert_text((34,180+i*50), sentence, fontsize=13)
                labels.append(dict(question=f"What is the {name} {key}?", answer=value,
                                   page=n, evidence=sentence))
        PDF.write_bytes(doc.tobytes(no_new_id=True))
    for q in ["Who designed the district?", "What is the shuttle fare?",
              "Is the cafe open on Sundays?", "What year was Kestrel founded?",
              "What is the postcode?", "Who supplies the batteries?"]:
        labels.append(dict(question=q, answer=None, page=None, evidence=None))
    LABELS.write_text(json.dumps(labels, indent=2), encoding="utf8")


if __name__ == "__main__":
    build()
