"""
images.py - توليد رسومات بالذكاء الاصطناعي عبر Cloudflare Workers AI (FLUX schnell، حصة مجانية يومية)،
مع ميزانية صور لكل فيديو وقاطع تلقائي عند نفاد الحصة، وخطة توزيع الصور على الفيديو.

الحصة المجانية 10,000 وحدة (Neurons) يوميًا مشتركة بين كل استعمالات Workers AI، وليست عدد صور ثابتًا،
لذلك MAX_IMAGES (افتراضيًا 30) تحمي الحصة، وأي فشل يعود تلقائيًا للخلفيات المرسومة بالكود.
"""
import base64
import io
import os
import time

import requests
from PIL import Image

from src.config import Config
from src.logger import Logger

STYLE = ("Flat colorful hand-drawn illustration, simple clean shapes, bold outlines, bright cheerful colors, "
         "wide landscape composition, no text, no letters, no logos, no watermark. Scene: ")

API = "https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{model}"


class CloudflareImages:
    def __init__(self):
        self.enabled = bool(Config.CLOUDFLARE_ACCOUNT_ID and Config.CLOUDFLARE_API_TOKEN)
        self.used = 0
        self.failures = 0
        self.stopped = False

    def available(self):
        return self.enabled and not self.stopped and self.used < Config.MAX_IMAGES

    def generate(self, prompt, out_path):
        """يرجّع out_path عند النجاح أو None. لا يرمي استثناءات."""
        if not self.available():
            return None
        url = API.format(account=Config.CLOUDFLARE_ACCOUNT_ID, model=Config.CF_IMAGE_MODEL)
        headers = {"Authorization": f"Bearer {Config.CLOUDFLARE_API_TOKEN}"}
        payload = {"prompt": (STYLE + prompt)[:1800], "steps": max(1, min(8, Config.CF_IMAGE_STEPS))}

        for attempt in range(1, 3):
            try:
                resp = requests.post(url, headers=headers, json=payload, timeout=90)
                if resp.status_code in (401, 403):
                    Logger.error("Cloudflare rejected the token (check CLOUDFLARE_API_TOKEN / account id)")
                    self.stopped = True
                    return None
                if resp.status_code == 429 or "neurons" in resp.text[:400].lower() or "quota" in resp.text[:400].lower():
                    Logger.warning("Cloudflare daily free allowance reached - using drawn backgrounds from now on")
                    self.stopped = True
                    return None
                resp.raise_for_status()
                img_bytes = self._extract(resp)
                im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
                im.save(out_path, "JPEG", quality=90)
                self.used += 1
                self.failures = 0
                return out_path
            except Exception as e:
                Logger.warning(f"Image generation failed (attempt {attempt}): {e}")
                time.sleep(2 * attempt)
        self.failures += 1
        if self.failures >= 3:
            Logger.warning("3 image failures in a row - disabling image generation for this video")
            self.stopped = True
        return None

    @staticmethod
    def _extract(resp):
        if resp.headers.get("content-type", "").startswith("image/"):
            return resp.content
        data = resp.json()
        res = data.get("result", data)
        b64 = res.get("image") if isinstance(res, dict) else None
        if not b64:
            raise ValueError(f"no image in response: {str(data)[:200]}")
        return base64.b64decode(b64)


def plan_budget(script, cap=None):
    """
    يوزّع ميزانية الصور: أولًا خلفية لكل قسم، ثم لقطات 'visual' موزعة بالتساوي على الفيديو.
    يرجّع (قائمة bg: [(section_idx, prompt)], قائمة visual: [scene_idx])
    """
    cap = Config.MAX_IMAGES if cap is None else cap
    bgs = [(i, s["bg_visual"]) for i, s in enumerate(script["sections"]) if s.get("bg_visual")][:cap]
    left = max(0, cap - len(bgs))
    cands = [i for i, sc in enumerate(script["scenes"]) if sc.get("visual")]
    if left <= 0 or not cands:
        return bgs, []
    if len(cands) > left:
        step = len(cands) / left
        cands = [cands[int(k * step)] for k in range(left)]
    return bgs, cands


def attach_images(script, workdir, client=None):
    """
    يولّد الصور المخططة ويربطها بالمشاهد (bg_image_path أو image_path+image_mode).
    مشاهد السبورة تبقى بالخلفية المرسومة. يرجّع عدد الصور الناجحة.
    """
    client = client or CloudflareImages()
    if not client.enabled:
        Logger.info("Cloudflare credentials not set - using drawn backgrounds only")
        return 0
    os.makedirs(workdir, exist_ok=True)
    bgs, visuals = plan_budget(script)
    Logger.info(f"Image plan: {len(bgs)} chapter backgrounds + {len(visuals)} full-screen illustrations")

    done = 0
    bg_paths = {}
    for si, prompt in bgs:
        p = client.generate(prompt, os.path.join(workdir, f"bg_{si}.jpg"))
        if p:
            bg_paths[si] = p
            done += 1
        elif client.stopped:
            break
    for sc in script["scenes"]:
        path = bg_paths.get(sc.get("section"))
        if path and not sc.get("board"):
            sc["bg_image_path"] = path

    for k, idx in enumerate(visuals):
        sc = script["scenes"][idx]
        p = client.generate(sc["visual"], os.path.join(workdir, f"vis_{idx}.jpg"))
        if p:
            sc["image_path"], sc["image_mode"] = p, "full"
            sc.pop("bubble", None)
            done += 1
        elif client.stopped:
            break
        time.sleep(0.3)
    Logger.info(f"Generated {done} images")
    return done
