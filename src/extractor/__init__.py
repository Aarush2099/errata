import base64
import http.client
import json
from io import BytesIO
from time import perf_counter

import pypdfium2 as pdfium

from src.schemas import check

MODEL = "nvidia/Nemotron-3.5-Super-VL"
CONTEXT = 1048576
CAP = 4096
PROMPT = """Transcribe the image only. Return a JSON object with key claims, an array
of objects with exactly page (integer 1), region, field and value. Use these literal
region and field names. Methods: n_test (integer), seeds (integer list),
disjoint (boolean describing split IDs), evaluation (use macro_f1_unweighted
for unweighted mean of per-run macro-F1), external (only if external ablation
accuracy is stated). Table 1: runs (integer), mean_f1 (mean macro-F1).
Figure 1: baseline and proposed (read the labels above their respective bars).
All scores are numeric percentages on 0-100 scale. Omit unreadable fields.
Do not correct the paper or infer missing values."""


def render(path):
    with pdfium.PdfDocument(path) as pdf:
        if len(pdf) != 1:
            raise ValueError("Expected one page")
        buf = BytesIO()
        pdf[0].render(scale=2).to_pil().save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("ascii")


def payload(image):
    content = [
        {"type": "text", "text": PROMPT},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + image}},
    ]
    return json.dumps(
        {
            "model": MODEL,
            "messages": [{"role": "user", "content": content}],
            "temperature": 0,
            "max_tokens": CAP,
            "response_format": {"type": "json_object"},
        }
    )


def request(body, key):
    conn = http.client.HTTPSConnection("api.tokenfactory.nebius.com", timeout=180)
    start = perf_counter()
    try:
        conn.request(
            "POST",
            "/v1/chat/completions",
            body,
            headers={
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json",
            },
        )
        response = conn.getresponse()
        raw = response.read()
        elapsed = perf_counter() - start
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}")
        return json.loads(raw), elapsed
    finally:
        conn.close()


def parse(reply):
    choice = reply["choices"][0]
    if choice["finish_reason"] != "stop":
        raise ValueError
    claims = json.loads(choice["message"]["content"])["claims"]
    if not isinstance(claims, list) or not claims:
        raise ValueError
    for claim in claims:
        check("ExtractedClaim", claim)
    if len({c["field"] for c in claims}) != len(claims):
        raise ValueError
    return claims
