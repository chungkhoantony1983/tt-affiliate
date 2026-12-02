#!/usr/bin/env python3
"""Self-check of the DR-0015 picture rules (subject matching, AI ban, media assignment). No network, no AI calls:
searchers and downloader are fakes. Run: .venv/bin/python scripts/selfcheck_travel_media.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import travel  # noqa: E402

travel.log = lambda msg: None
SNAP = travel.load_profiles("vn", "en-us", "food")
PREP = travel.load_profiles("vn", "en-us", "prep")


def cand(cid, tags, provider="pixabay", lic="Pixabay Content License"):
    domain = travel.PROVIDER_DOMAIN[provider]
    return {"provider": provider, "id": cid, "type": "video", "page": f"https://{domain}/v/{cid}", "author": "a",
            "license": lic, "tags": tags, "duration": 20.0, "variants": [{"url": f"https://{domain}/{cid}.mp4",
                                                                           "w": 1080, "h": 1920}]}


# --- matching
match = travel.subject_match
assert match({"tags": "Phở-bò, noodle-soups"}, ["pho", "noodle soup"]) == ["pho", "noodle soup"]   # D-3
assert match({"tags": "phone, saxophone"}, ["pho"]) == []                                          # D-4
assert match({"tags": "noodle, soup"}, ["noodle soup"]) == []                                      # not across tags
assert travel.candidate_ok(cand("1", "pho, noodle"), SNAP, ["pho"])                                # D-5
assert not travel.candidate_ok(cand("1", "pho, noodle soup"), SNAP, ["noodle soup"])
assert not travel.candidate_ok(cand("2", "vietnam, windmill"), SNAP, ["pho"])                      # D-1
assert not travel.candidate_ok(cand("3", "pho, ai generated"), SNAP, ["pho"])                      # D-18
wiki = cand("4", "File:Pho bo Hanoi.jpg", "wikimedia", "CC BY-SA 4.0")
assert travel.candidate_ok(wiki, SNAP, ["pho"])                                                    # D-6

# seen on real stock: a street ("thành phố") is not pho, a promo clip lists everything, fish-cake soup is not bun cha
assert not travel.candidate_ok(cand("8", "city, vietnam, street, thành phố"), SNAP, ["pho"])
assert not travel.candidate_ok(cand("9", "vietnam, hanoi, saigon, mekong, halong, pho, sapa"), SNAP, ["pho"])
assert not travel.candidate_ok(cand("10", "bun cha ca, vietnam"), SNAP, ["bun cha"])
assert travel.candidate_ok(cand("11", "phở, hanoi, vietnam"), SNAP, ["pho"])

# a place / region beside a local dish is dropped, from Groq or from the operator; the scene stays AI-eligible
for raw_subject in ("pho Ha Noi", "pho Nam", "Hanoi pho", "pho Ho Chi Minh City", "southern pho bowl"):
    assert travel.clean_subjects([raw_subject], SNAP) == ["pho"], raw_subject
    assert travel.ai_ok([raw_subject], SNAP), raw_subject
assert travel.clean_subjects(["pho thin"], SNAP) == ["pho thin"] and travel.clean_subjects(["nam pho"], SNAP) == ["nam pho"]
for name in ("Pho Ha Noi ban dem", "Dong nguoi tren pho Ha Noi ban dem", "Pho Hang Chieu"):   # unaccented street photos
    assert not travel.candidate_ok({**cand("12", name, "wikimedia", "CC0"), "match": name}, SNAP, ["pho"]), name
assert travel.candidate_ok({**cand("13", "Phở Hà Nội", "wikimedia", "CC0"), "match": "Phở Hà Nội"}, SNAP, ["pho"])
assert travel.candidate_ok(cand("14", "pho, thai basil, vietnam"), SNAP, ["pho"])
for banned in ("uncle ho", "taxi driver", "grandma", "farmer", "children"):
    assert not travel.ai_ok([banned], SNAP), banned

# --- subjects and queries
assert travel.clean_subjects(["Vietnam", "viet nam", "pho", "a very long subject here", "x/y"], SNAP) == ["pho"]
assert travel._queries({"subject": ["pho", "noodle soup"], "line": ""}, "What is it?", SNAP) == ["pho"]
for raw_subject, want in (("Vietnamese banh mi", "banh mi"), ("bun cha bowl", "bun cha"), ("bowl of pho", "pho"),
                          ("pho bowl", "pho"), ("bun bo hue", "bun bo hue"), ("lacquer bowl", "lacquer bowl")):
    assert travel.clean_subjects([raw_subject], SNAP) == [want], raw_subject
# only the main subject accepts stock; only title / tags prove it; another country anywhere rejects it
assert not travel.candidate_ok(cand("5", "cilantro, vietnam"), SNAP, ["banh mi", "cilantro"])
long_text = {**cand("6", "File:Grilled beef.jpg | Vietnamese food | banh mi, pho", "wikimedia", "CC0"),
             "match": "Grilled beef"}
assert not travel.candidate_ok(long_text, SNAP, ["banh mi"])
assert not travel.candidate_ok({**long_text, "match": "Grilled pork"}, SNAP, ["grilled pork"])   # "Vietnamese" in category only
for place in ("Rayong, Thailand", "Sham Shui Po, Hong Kong", "China"):
    bad = {**cand("7", f"File:Bun cha.jpg | {place}", "wikimedia", "CC0"), "match": "Bun cha"}
    assert not travel.candidate_ok(bad, SNAP, ["bun cha"]), place
    assert travel.candidate_ok({**bad, "tags": "File:Bun cha.jpg | Hanoi"}, SNAP, ["bun cha"])
for place in ("Saigon", "Ho Chi Minh City"):                                                       # D-11d
    qs = travel._queries({"subject": ["pho"], "line": ""}, f"Pho in {place}?", SNAP)
    assert qs[0] == "pho" and len(qs) > 1 and all(q.endswith("pho") for q in qs), qs

# --- AI ban looks at the subject only
assert travel.ai_ok(["pho"], SNAP) and travel.ai_ok(["bun bo hue"], SNAP)
for banned in (["hoan kiem lake"], ["Hanoi"], ["Ho Chi Minh City"], ["old temples"], ["pho", "street sign"],
               ["ha long bay cruise boat"], [], ["vietnam"], ["street vendor"], ["old women"], ["chef"],
               ["hoan kiem"], ["ha long"], ["pho thin"], ["highlands coffee"], ["portrait"]):
    assert not travel.ai_ok(banned, SNAP), banned
assert not travel.ai_ok(["pho"], PREP)

# --- script: number check on the Groq part only (D-17, D-17b), outro per pillar (D-15b)
FACTS = [{"id": "f1", "claim": "clear broth", "quote": "Northern pho has a clear broth and lemon.", "tier": 1,
          "category": "food", "source_name": "S", "checked_on": "2026-11-18"}]
TOPIC = {"question": "Northern or Southern pho?", "destination": "vn", "audience": "en-us", "pillar": "food"}
raw = {"caption": "Northern pho has a clear broth.", "segments": [
    {"kind": "hook", "line": "x", "text": "x", "subs": {"vi": "Phở nào?"}, "compare": True,
     "subject": ["pho"], "image_prompt": "Two bowls of pho side by side"},
    {"kind": "answer", "line": "Northern pho has a clear broth.", "text": "Clear broth", "subs": {"vi": "Nước trong."},
     "fact_ids": ["f1"], "subject": ["pho"], "image_prompt": "A bowl of pho with 3 herbs"}]}
script = travel.build_script(raw, TOPIC, SNAP, FACTS)
assert script["segments"][-1]["line"] == script["segments"][-1]["text"] == SNAP["pillar"]["outro_line"]["en"]
assert any("Gợi ý ảnh" in e for e in travel.check_script(script, FACTS, SNAP, TOPIC["question"]))
script["segments"][1]["image_prompt"] = "A bowl of pho with clear broth"
assert not [e for e in travel.check_script(script, FACTS, SNAP, TOPIC["question"]) if "Gợi ý ảnh" in e]
visa = [{**FACTS[0], "category": "visa"}]
assert travel.build_script(raw, TOPIC, SNAP, visa)["segments"][-1]["line"].startswith("Check the official site")


# --- GĐ 2: story (D-21, D-22, D-23). Groq output is faked.
SERIES = travel.load_profiles("vn", "en-us", "food", "pho-north-south")
# the shipped pho series promises no next video; the teaser feature is still checked with one added here
SERIES["series"] = {**SERIES["series"], "teaser_text": {"en": "Next time"},
                    "next_teaser": {"en": "Next time: where to try it in Hanoi. Follow along.", "vi": "Lần sau: ăn thử ở đâu tại Hà Nội. Theo dõi nhé."}}
QUOTES = ["Northern pho has a clear broth.", "Hanoi cooks serve it with lemon.", "Southern pho has plenty of herbs.",
          "In the south it comes with bean sprouts.", "Pho is a noodle soup."]
FIVE = [{**FACTS[0], "id": f"f{n}", "claim": q, "quote": q} for n, q in enumerate(QUOTES, 1)]
Q = "What's the difference between Northern and Southern pho?"
STORY_TOPIC = {**TOPIC, "question": Q, "series": "pho-north-south"}


def part(kind, beat, line, ids=(), subject=("pho",)):
    return {"kind": kind, "beat": beat, "line": line, "text": "Pho", "subs": {"vi": " ".join("Phở." for _ in travel.split_sentences(line))}, "fact_ids": list(ids),
            "subject": list(subject), "image_prompt": "A bowl of pho"}


def story(parts, facts, snap):
    out = travel.build_script({"caption": "Pho.", "segments": [part("hook", "hook", "x"), *parts]}, STORY_TOPIC, snap, facts)
    return out, travel.check_script(out, facts, snap, Q)


full = [part("bridge", "hook", "Planning a trip? Here's what changes."), part("bridge", "a", "So, let's start up north."),
        part("answer", "a", QUOTES[0], ["f1"]), part("answer", "a", QUOTES[1], ["f2"], ["herbs"]),
        part("bridge", "b", "Now head south."), part("answer", "b", QUOTES[2], ["f3"]),
        part("answer", "b", QUOTES[3], ["f4"])]
script, errs = story(full, FIVE, SERIES)
assert not errs, errs                                                                               # D-21
segs = script["segments"]
assert [s["kind"] for s in segs] == ["hook", "bridge", "bridge", "answer", "answer", "bridge", "answer", "answer", "teaser"]
assert [s["beat"] for s in segs] == ["hook", "hook", "a", "a", "a", "b", "b", "b", "teaser"]
assert segs[0]["text"] == "Northern vs Southern pho?" and segs[0]["line"] == Q and segs[4]["subject"] == ["pho"]
assert len(segs[-1]["line"].split()) <= travel.MAX_BRIDGE_WORDS

short, errs = story(full[:3] + full[4:6], FIVE[:1] + FIVE[2:3], SERIES)                              # D-22
assert not errs, errs
assert [s["kind"] for s in short["segments"]] == ["hook", "bridge", "answer", "answer", "teaser"]
assert all(s["fact_ids"] for s in short["segments"] if s["kind"] == "answer")
one, errs = story([part("answer", "a", QUOTES[0], ["f1"])], FIVE[:1], SNAP)
assert not errs and [s["kind"] for s in one["segments"]] == ["hook", "answer", "outro"]              # no padding
visa_story, errs = story(full, [{**f, "category": "visa"} for f in FIVE], SERIES)
assert [s["kind"] for s in visa_story["segments"][-2:]] == ["teaser", "outro"]                       # C-0002-4
for bad in ("The best pho is here.", "Here are 2 bowls.", "Two bowls, one name.", "Sweeter than you think.",
            "Now we visit Bangkok.", "one two three four five six seven eight nine ten eleven twelve thirteen"):
    script["segments"][1]["line"] = bad
    for strict in (True, False):                                                                    # D-23
        assert any("Cảnh 2" in e for e in travel.check_script(script, FIVE, SERIES, Q, strict=strict)), bad
for ok in ("Let's head to Northern Vietnam.", "I'm hungry. You'll see why."):
    script["segments"][1]["line"] = ok
    assert not travel.check_script(script, FIVE, SERIES, Q, strict=False), ok
script["segments"][1]["line"] = "Now head south."
script["segments"][3]["line"] = "Northern pho is the best."
assert any("'best'" in e for e in travel.check_script(script, FIVE, SERIES, Q, strict=False))
assert not travel.banned_in("a bestseller thanks", SNAP, bridge=True)
assert not travel.banned_in("Ride to the top of the peak. Never wear shoes.", SNAP)
assert travel.banned_in("A top pick.", SNAP) == ["top"] and travel.banned_in("Never miss it.", SNAP, bridge=True)

nosub, _ = story([part("answer", "a", QUOTES[0], ["f1"], []), part("answer", "b", QUOTES[2], ["f3"], [])], FIVE, SNAP)
assert [s["subject"] for s in nosub["segments"][:-1]] == [["pho"]] * 3

# a failing bridge is dropped instead of losing the video
real = travel.write_script
travel.write_script = lambda *a: story([part("bridge", "hook", "The best part."), part("answer", "a", QUOTES[0], ["f1"])],
                                       FIVE[:1], SNAP)[0]
kept, errs = travel.write_and_check(STORY_TOPIC, FIVE[:1], SNAP)
travel.write_script = real
assert not errs and "bridge" not in [s["kind"] for s in kept["segments"]]


# --- media assignment
def scene(kind, subject, line="Pho is a soup."):
    return {"kind": kind, "line": line, "subject": subject, "prompt_subject": subject, "image_prompt": "A bowl"}


calls = []


def searcher(results):
    def run(q):
        calls.append(q)
        return results.get(q, [])
    return run


def build(script, out, results):
    calls.clear()
    travel.build_media(script, TOPIC, SNAP, out, {p: searcher(results if p == "pixabay" else {}) for p in
                                                  ("pixabay", "pexels", "wikimedia")},
                       lambda url, dest, provider: dest.write_bytes(b"x"))
    travel.write_prompts(out, script, SNAP)


with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    script = {"segments": [scene("hook", ["pho"]), scene("answer", ["noodle soup"]), scene("answer", ["herbs"]),
                           scene("outro", [], "Bye.")], "media": []}
    found ={"pho": [cand("W", "vietnam, windmill"), cand("A", "pho, vietnam")],
             "noodle soup": [cand("B", "noodle soup, vietnam")]}
    build(script, out, found)
    segs = script["segments"]
    assert [m["id"] for m in script["media"]] == ["A", "B"] and "vietnam" not in calls
    assert segs[2]["media_flag"] == "missing" and "media" not in segs[2]                           # D-7, D-8
    assert segs[3]["media"] == segs[0]["media"]
    text = (out / "prompts.txt").read_text(encoding="utf-8")
    assert "CẢNH 3 —" in text and "vertical 9:16" in text and "CẢNH 1 —" not in text

    # operator pictures win; the outro follows the hook; building twice adds nothing
    (out / "canh_1.png").write_bytes(b"x")
    (out / "canh_3.png").write_bytes(b"x")
    for _ in range(2):
        build(script, out, found)
        assert [m["provider"] for m in script["media"]] == ["ai", "pixabay", "ai"]
        assert segs[3]["media"] == segs[0]["media"] == 0 and not calls
    assert not (out / "prompts.txt").exists()                                                      # D-9, D-9b, D-10
    ai = script["media"][0]
    assert travel.ai_media_problem(ai, out, segs[0], SNAP) is None
    for bad in ({**ai, "file": "../x.png"}, {**ai, "file": "clip_0.mp4"}, {**ai, "page": "https://evil.example"}):
        assert travel.ai_media_problem(bad, out, segs[0], SNAP)                                    # D-13
    post = travel.write_post_kit(out, script, FACTS, SNAP).read_text(encoding="utf-8")
    assert "ảnh AI ở cảnh 1, 3, 4:" in post and "Pho → fuh (cảnh 1, 2, 3)" in post                  # D-15, D-16
    travel.write_credits(out, script)
    assert (out / "credits.txt").read_text(encoding="utf-8").count("AI-generated image canh_") == 2

    # remove the picture: the very clip the operator saw comes back, nothing searched or downloaded again (D-9c)
    stock = dict(segs[0]["stock"]["media"])
    (out / "canh_1.png").unlink()
    build(script, out, {})
    assert script["media"][segs[0]["media"]] == stock and stock["id"] == "A" and not calls

    # a banned subject with a picture is refused even when script.json says ai_ok (D-12)
    segs[2]["subject"], segs[2]["ai_ok"] = ["hoan kiem lake"], True
    try:
        build(script, out, found)
        raise AssertionError("banned AI picture accepted")
    except ValueError as e:
        assert "Cảnh 3" in str(e)
    try:
        travel.render(script, FACTS, SNAP, out)
        raise AssertionError("render accepted a banned AI picture")
    except ValueError as e:
        assert "C-0015-7" in str(e)
    (out / "canh_3.png").unlink()
    build(script, out, found)
    assert "không dùng ảnh AI" in (out / "prompts.txt").read_text(encoding="utf-8")                 # D-11

    # subject changed back: ai_ok again, new prompt, stock searched again (D-11c)
    segs[2]["subject"] = ["pho"]
    build(script, out, {**found, "pho": found["pho"] + [cand("C", "pho, hanoi")]})
    assert segs[2]["ai_ok"] and script["media"][segs[2]["media"]]["id"] == "C"
    assert segs[2]["paste_prompt"].startswith("Close-up photo of pho, ")
    segs[2]["original_prompt"] = {"subject": ["herbs"], "prompt": "A detailed bowl"}
    segs[2]["subject"] = ["herbs"]
    build(script, out, {})
    assert segs[2]["image_prompt"] == "A detailed bowl"   # the first subject brings its prompt back
    # searching again for a scene may return its own previous clip (here its file was lost)
    own = segs[0]["stock"]["media"]
    (out / own["file"]).unlink()
    build(script, out, found)
    assert script["media"][segs[0]["media"]]["id"] == own["id"]

# comparison question: no stock search at all (D-7c); nothing found anywhere is not an error (D-7b)
with tempfile.TemporaryDirectory() as tmp:
    script = {"segments": [{**scene("hook", ["pho"]), "compare": True}, scene("answer", ["pho"]),
                           scene("outro", [])], "media": []}
    build(script, Path(tmp), {"pho": [cand("A", "pho, vietnam")]})
    assert not calls and travel.missing_scenes(script) == [1, 2] and not script["media"]
    del script["segments"][0]["compare"]
    build(script, Path(tmp), {})
    assert travel.missing_scenes(script) == [1, 2]

# one picture per beat: the sharers follow the owner (the answer), one yes confirms all of them
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    script = {"format": "story", "segments": [
        {**scene("hook", ["pho"]), "beat": "hook"}, {**scene("bridge", ["pho"]), "beat": "a"},
        {**scene("answer", ["pho"]), "beat": "a"}, {**scene("answer", ["pho"]), "beat": "a"},
        {**scene("answer", ["pho"]), "beat": "b"}, {**scene("teaser", []), "beat": "teaser"}], "media": []}
    found = {"pho": [cand(i, "pho, vietnam") for i in ("A", "B", "C", "D")]}
    build(script, out, found)
    segs = script["segments"]
    assert [m["id"] for m in script["media"]] == ["A", "B", "C"]
    assert [s["media"] for s in segs] == [0, 1, 1, 1, 2, 0]
    assert [s.get("shares") for s in segs] == [None, 2, None, 2, None, 0]
    assert travel.unconfirmed_scenes(script, out) == [1, 3, 5]
    name = script["media"][1]["file"]
    segs[2]["visual_ok"] = {"file": name, "sha256": travel.hashlib.sha256((out / name).read_bytes()).hexdigest()}
    assert travel.unconfirmed_scenes(script, out) == [1, 5]
    segs[1]["shares"], segs[2]["shares"] = 2, 1   # hand-edited loop cannot hide anything
    del segs[2]["visual_ok"]
    assert {2, 3} & set(travel.unconfirmed_scenes(script, out))
    # nothing found: only the owners are asked for a picture, and one upload serves the beat
    build(script, out, {})
    script["rejected_media"] = [["pixabay", i] for i in "ABCD"]
    build(script, out, {})
    assert travel.missing_scenes(script) == [1, 3, 5]
    assert "dùng chung cho cảnh 2, 4" in (out / "prompts.txt").read_text(encoding="utf-8")
    for n in (1, 3, 5):
        (out / f"canh_{n}.png").write_bytes(b"x")
    build(script, out, {})
    assert not travel.missing_scenes(script) and len(script["media"]) == 3
    assert all(travel.ai_media_problem(m, out, segs[i], SNAP) is None for i, m in zip((0, 2, 4), script["media"]))
    # D-21: real render, frames of the joined video == sum of the scenes (hard cuts, no xfade)
    from PIL import Image
    import re
    import subprocess
    for n in (1, 3, 5):
        Image.new("RGB", (1080, 1920), (90, 60, 30)).save(out / f"canh_{n}.png")
    for i, s in enumerate(segs):
        s.update(text="Pho", subs={"vi": "Phở."}, duration=1.3, fact_ids=[])
        subprocess.run([travel.demo._ffmpeg_bin(), "-y", "-v", "error", "-f", "lavfi", "-i", "sine=duration=1.3",
                        str(out / f"audio_{i}.mp3")], check=True)
    build(script, out, {})
    travel.render(script, [], SNAP, out)
    err = subprocess.run([travel.demo._ffmpeg_bin(), "-i", str(out / "video.mp4"), "-map", "0:v", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    frames = int(re.findall(r"frame=\s*(\d+)", err)[-1])
    assert abs(frames - sum(s["scene_dur"] for s in segs) * travel.FPS) <= len(segs), frames
    # a shared AI picture cannot leak into another beat (C-0015-7)
    segs[4]["media"] = segs[2]["media"]
    try:
        travel.render(script, [], SNAP, out)
        raise AssertionError("picture of another beat accepted")
    except ValueError as e:
        assert "C-0015-7" in str(e)

# § 4.9: a person's yes is tied to the file's bytes; a rejected clip never comes back, for any scene
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    script = {"segments": [scene("hook", ["pho"]), scene("answer", ["pho"]), scene("outro", [], "Bye.")], "media": []}
    found = {"pho": [cand(i, "pho, vietnam") for i in ("X", "Y", "Z")]}
    segs = script["segments"]

    def shown(i):
        return script["media"][segs[i]["media"]]["id"]

    def confirm(i):
        name = script["media"][segs[i]["media"]]["file"]
        segs[i]["visual_ok"] = {"file": name, "sha256": travel.hashlib.sha256((out / name).read_bytes()).hexdigest()}

    build(script, out, found)
    assert travel.unconfirmed_scenes(script, out) == [1, 2] and shown(0) == "X" and shown(1) == "Y"
    confirm(0)
    assert travel.unconfirmed_scenes(script, out) == [2]                                           # D-33: outro follows
    confirm(1)
    assert not travel.unconfirmed_scenes(script, out)
    script["rejected_media"] = [["pixabay", "Y"], ["x", "../a"], "junk"]
    assert travel.rejected_stock(script) == {("pixabay", "Y")}                                     # D-36
    build(script, out, found)
    assert shown(1) == "Z" and shown(0) == "X" and travel.unconfirmed_scenes(script, out) == [2]   # D-30
    script["rejected_media"].append(["pixabay", "Z"])
    build(script, out, found)
    assert segs[1]["media_flag"] == "missing"                                                      # D-32
    segs[1]["subject"] = ["banh mi"]
    build(script, out, {"banh mi": [cand("Y", "banh mi"), cand("Z", "banh mi")]})
    assert segs[1]["media_flag"] == "missing"                                                      # D-31
    (out / script["media"][segs[0]["media"]]["file"]).write_bytes(b"replaced")
    assert 1 in travel.unconfirmed_scenes(script, out)                                             # D-34

# DR-0019: the operator's own photo (tu_chup_N), vouched for by Studio's sha256 (D-5..D-7, D-10c, D-24)
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    own_script = {"segments": [scene("hook", ["pho"]), scene("answer", ["visa"]), scene("outro", [], "Bye.")],
                  "media": []}
    segs = own_script["segments"]
    found = {"pho": [cand("A", "pho, vietnam")], "visa": [cand("V", "visa, vietnam")]}
    build(own_script, out, found)

    def vouch(i, path):
        segs[i]["own_photo"] = {"file": path.name, "sha256": travel.hashlib.sha256(path.read_bytes()).hexdigest(),
                                "at": "2026-12-02T10:00:00", "private_info": False}

    photo = out / "tu_chup_2.jpg"
    photo.write_bytes(b"mine")
    try:
        build(own_script, out, found)   # no own_photo record: refused (C-0019-2)
        raise AssertionError("unvouched own photo accepted")
    except ValueError as e:
        assert "Cảnh 2: ảnh tự chụp đã bị đổi ngoài Studio" in str(e) and "Thay ảnh" in str(e)
    vouch(1, photo)
    build(own_script, out, found)
    m = own_script["media"][segs[1]["media"]]
    assert m == {"file": "tu_chup_2.jpg", "provider": "own", "type": "image", "license": "Own photo",
                 "author": "Own photo, operator (rights confirmed on Studio)", "page": "", "id": "tu_chup_2"}
    assert (segs[1].get("stock") or {}).get("media", {}).get("provider") != "own"                  # C-0019-7
    travel.write_credits(out, own_script)
    credits = (out / "credits.txt").read_text(encoding="utf-8")
    assert "Own photo tu_chup_2.jpg (scene 2)" in credits and "AI-generated image" not in credits
    post = travel.write_post_kit(out, own_script, FACTS, SNAP).read_text(encoding="utf-8")
    assert "Some photos taken by the creator." in post and "ảnh AI ở cảnh" not in post
    photo.write_bytes(b"other")   # changed outside Studio: build_media and render both refuse
    for call in (lambda: build(own_script, out, found), lambda: travel.render(own_script, FACTS, SNAP, out)):
        try:
            call()
            raise AssertionError("tampered own photo accepted")
        except ValueError as e:
            assert "Cảnh 2" in str(e)
    assert "bị đổi ngoài Studio" in travel.refused_uploads(own_script, SNAP, out)[0]                # D-6
    vouch(1, photo)
    (out / "canh_2.png").write_bytes(b"x")   # both kinds on one scene (hand copied): C-0019-4 sentence
    assert travel.refused_uploads(own_script, SNAP, out) == [
        "Cảnh 2 có cả ảnh AI và ảnh tự chụp. Mở Studio, bấm Bỏ ảnh này ở một trong hai rồi Dựng lại video."]
    (out / "canh_2.png").unlink()
    build(own_script, out, found)
    good = own_script["media"][segs[1]["media"]]
    for bad in ({**good, "file": "../x.jpg"}, {**good, "file": "tu_chup_9.gif"}, {**good, "file": "tu_chup_3.jpg"}):
        own_script["media"][segs[1]["media"]] = bad   # D-24: never reaches the stock checks
        try:
            travel.render(own_script, FACTS, SNAP, out)
            raise AssertionError(f"accepted {bad['file']}")
        except ValueError as e:
            assert "Bỏ ảnh này" in str(e), e
    own_script["media"][segs[1]["media"]] = good
    photo.unlink()   # removed: stock comes back (D-10c)
    del segs[1]["own_photo"]
    build(own_script, out, found)
    assert own_script["media"][segs[1]["media"]]["provider"] == "pixabay"
    (out / "tu_chup_3.jpg").write_bytes(b"x")   # the outro never takes an upload (C-0019-5)
    build(own_script, out, found)
    assert own_script["media"][segs[2]["media"]] == own_script["media"][segs[0]["media"]]

# folders made before DR-0015 are left alone (D-19)
old = {"segments": [{"kind": "hook", "line": "x", "media": 0}], "media": [{"file": "clip_0.mp4"}]}
travel.build_media(old, TOPIC, SNAP, Path("/nonexistent"))
assert old == {"segments": [{"kind": "hook", "line": "x", "media": 0}], "media": [{"file": "clip_0.mp4"}]}

# DR-0017: text cards (D-1, D-3, D-5, D-6, D-7, D-9)
FACTS = [{"id": "f1", "quote": "The e-visa fee is US$25 for a single entry.", "source_name": "Immigration",
          "checked_on": "2026-11-01"}]
NONE = {p: (lambda q: []) for p in ("pixabay", "pexels", "wikimedia")}


def answer(card_text, **extra):
    return {**scene("answer", ["visa"], "The e-visa costs 25 USD."), "fact_ids": ["f1"], "card_text": card_text, **extra}


with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    segs = [scene("hook", ["visa"]), answer("E-visa: 25 USD", beat="a"), answer("E-visa: 30 USD", beat="a2"),
            answer("", beat="b"), scene("outro", [], "Bye.")]
    for n, s in enumerate(segs[2:4], 1):
        s["subject"] = s["prompt_subject"] = [f"visa {n}"]
    script = {"segments": segs, "media": []}

    def cards():
        travel.build_media(script, TOPIC, PREP, out, NONE, None, facts=FACTS)
        travel.write_prompts(out, script, PREP)
        return [m["file"] for m in script["media"] if m["provider"] == "card"]

    assert cards() == ["_the_1.png", "_the_2.png", "_the_3.png"]            # hook card is outside the limit
    assert travel.missing_scenes(script) == [4] and segs[4]["media"] == segs[0]["media"]          # D-5, outro
    assert "2 thẻ chữ" in (out / "prompts.txt").read_text(encoding="utf-8")
    assert not any("stock" in s for s in segs)
    assert travel.card_words(2, segs[1], FACTS, PREP) == "E-visa: 25 USD"                        # D-1
    for bad in ("E-visa: 30 USD", "", "one two three four five six seven eight nine", "thirty dollars"):   # D-3, D-9
        assert travel.card_words(3, {**segs[2], "card_text": bad}, FACTS, PREP) == segs[2]["line"], bad
    first = (out / "_the_2.png").read_bytes()
    segs[1]["visual_ok"] = {"file": "_the_2.png", "sha256": travel.hashlib.sha256(first).hexdigest()}
    cards()
    assert (out / "_the_2.png").read_bytes() == first and 2 not in travel.unconfirmed_scenes(script, out)
    segs[1]["card_text"] = "Single entry: 25 USD"
    cards()
    assert 2 in travel.unconfirmed_scenes(script, out)                                           # D-8
    segs[1]["no_card"] = True
    assert cards()[1:] == ["_the_3.png", "_the_4.png"] and segs[1]["media_flag"] == "missing"    # D-7
    segs[2]["subject"] = segs[2]["prompt_subject"] = ["pho"]
    travel.build_media(script, TOPIC, SNAP, out, NONE, None, facts=FACTS)
    assert segs[2]["media_flag"] == "missing"                                                    # D-6: AI allowed

with tempfile.TemporaryDirectory() as tmp:   # answers sharing a picture: other words need their own card
    out = Path(tmp)

    def shared(*words):
        segs = [scene("hook", ["visa"])] + [answer(w, beat="a") for w in words]
        script = {"segments": segs, "media": []}
        travel.build_media(script, TOPIC, PREP, out, NONE, None, facts=FACTS)
        return script, segs

    script, segs = shared("E-visa: 25 USD", "E-visa: 25 USD")
    assert segs[2]["shares"] == 1 and segs[2]["media"] == segs[1]["media"]
    script, segs = shared("E-visa: 25 USD", "Single entry fee")
    assert "shares" not in segs[2] and segs[2]["media"] != segs[1]["media"]
    script, segs = shared("E-visa: 25 USD", "Single entry fee", "Pay 25 USD")
    assert travel.missing_scenes(script) == [4] and "media" not in segs[3]   # over the limit: stuck, not mislabelled

shaped = travel._shape_story([   # a bridge in front of an answer that left "subject" out
    {"kind": "hook", "beat": "hook", "subject": ["bun cha"], "image_prompt": ""},
    {"kind": "answer", "beat": "a", "subject": ["bun cha"], "image_prompt": "p"},
    {"kind": "bridge", "beat": "b", "subject": [], "image_prompt": ""},
    {"kind": "answer", "beat": "b", "subject": [], "image_prompt": ""},
    {"kind": "answer", "beat": "b", "subject": [], "image_prompt": ""}])
assert [s["subject"] for s in shaped] == [["bun cha"]] * 5, shaped

# DR-0017 addendum: lines against quotes (fake Groq)
import os  # noqa: E402

calls = []


def results(*problems):
    return {"results": [{"id": 2, "problems": list(problems)}, {"id": "caption", "problems": []}]}


reply = results({"phrase": "costs", "reason": "Lý do"})


def fake_groq(prompt, shorter, temperature=0.4):
    calls.append(prompt)
    if reply is None:
        raise RuntimeError("down")
    return reply


real_groq, travel._groq_json = travel._groq_json, fake_groq
os.environ["GROQ_API_KEY"] = "fake"
script = {"segments": [scene("hook", ["visa"]), answer("E-visa: 25 USD"), scene("outro", [], "Bye.")],
          "caption": "Fee.", "media": []}
travel.check_claims(script, FACTS, "Q?")
assert len(calls) == 1 and "US$25" in calls[0] and "card_text" not in calls[0].split("ITEMS:")[1]   # not a card
assert travel.pending_claims(script, FACTS) == ["2"] and script["caption_check"]["status"] == "ok"
travel.check_claims(script, FACTS, "Q?")
assert len(calls) == 1                                                       # unchanged words: no call
script["segments"][1]["claim_check"]["status"] = "kept"
travel.check_claims(script, FACTS, "Q?")
assert len(calls) == 1 and not travel.pending_claims(script, FACTS)
script["segments"][1]["line"] = "It costs 25 USD."
reply = None
travel.check_claims(script, FACTS, "Q?")
assert script["segments"][1]["claim_check"]["status"] == "unchecked" and not travel.pending_claims(script, FACTS)
for reply in ({"oops": 1}, {"results": []}):   # a malformed or silent reply is not a pass
    travel.check_claims(script, FACTS, "Q?")
    assert script["segments"][1]["claim_check"]["status"] == "unchecked"
reply = results({"phrase": "x", "reason": "y"})
travel.check_claims(script, FACTS, "Q?")
assert travel.pending_claims(script, FACTS) == ["2"]
for n, (problems, want) in enumerate(((["adds crunch"], "flag"), ([None], "unchecked"), ([7], "unchecked"))):
    script["segments"][1]["line"] = f"Variant {n}."
    reply = results(*problems)
    travel.check_claims(script, FACTS, "Q?")
    assert script["segments"][1]["claim_check"]["status"] == want, problems
script["segments"][1]["line"] = "It costs 25 USD."
reply = results({"phrase": "x", "reason": "y"})
travel.check_claims(script, FACTS, "Q?")
script["segments"][1]["line"] = "Changed."
assert not travel.pending_claims(script, FACTS)                              # an old flag dies with the old words
os.environ["GROQ_API_KEY"] = ""
n = len(calls)
travel.check_claims(script, FACTS, "Q?")
assert len(calls) == n and script["segments"][1]["claim_check"]["status"] == "unchecked"
travel._groq_json = real_groq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.api import studio_travel  # noqa: E402

flagged = {"segments": [{"claim_check": {"status": "flag"}}, {"claim_check": {"status": "kept"}}, {}],
           "caption_check": {"status": "flag"}}
assert studio_travel.claim_flags(flagged) == [1, "caption"] and studio_travel.claim_flags({}) == []

from app.api import studio  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:   # a new caption must not slip past the check
    folder = Path(tmp) / "travel" / "t1"
    folder.mkdir(parents=True)
    (folder / "video.mp4").write_bytes(b"x")
    (folder / "topic.json").write_text("{}", encoding="utf-8")
    (folder / "script.json").write_text(
        '{"segments": [{"kind": "hook", "line": "x"}], "caption": "Fee.", "caption_check": {"status": "flag"}}',
        encoding="utf-8")
    os.environ["VIDEO_ROOT"] = tmp
    assert not studio._save_video("t1", studio.VideoEdit(caption="Fee. "))["needs_render"]
    assert studio._save_video("t1", studio.VideoEdit(caption="Fee!"))["needs_render"]

print("selfcheck_travel_media: OK")
