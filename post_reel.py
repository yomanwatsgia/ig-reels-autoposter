import json
import os
import random
import sys
import time
import urllib.parse
import urllib.request

IG_USER_ID = os.environ["IG_USER_ID"]
IG_ACCESS_TOKEN = os.environ["IG_ACCESS_TOKEN"]
GITHUB_REPO = os.environ.get("GITHUB_REPOSITORY", "yomanwatsgia/ig-reels-autoposter")
BRANCH = "main"
SKIP_JITTER = os.environ.get("SKIP_JITTER", "false").lower() == "true"

CAPTIONS = [
    "Rate this pair 1–10 🔥👇",
    "Tag someone who needs to see this 💕",
    "Perfect match or nah? 👀✨",
    "Vibe check ✅💯",
    "Wait for it... 😍",
    "Which one is your favorite? 💬👇",
    "This duo hits different 🔥💫",
    "Send this to your partner ❤️",
    "10/10 energy right here ✨",
    "Tell me this isn't iconic 😍🙌",
    "Goals or what? 💖👇",
    "Drop a ❤️ if you agree!",
    "Unmatched vibes 🔥✨",
    "Who else loves this? 👀💕",
    "Save this for later 📌✨",
]

HASHTAGS = [
    "#couplegoals", "#aesthetic", "#reelsinstagram", "#trendingreels",
    "#viralreels", "#explorepage", "#lovevibes", "#pairings", "#ship",
    "#instagood", "#fyp", "#mood", "#dailyreels", "#romanticvibes",
    "#reelitfeelit", "#explore", "#trendingnow", "#viralvideos",
    "#couplereels", "#cutevibes", "#instareels", "#relationshipgoals",
    "#lovestory", "#vibes", "#reelsdaily",
]


def api_request(url, data=None):
    if data is not None:
        encoded = urllib.parse.urlencode(data).encode("utf-8")
        req = urllib.request.Request(url, data=encoded, method="POST")
    else:
        req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    if not SKIP_JITTER:
        # 15% chance to skip a slot so daily post count varies naturally (2 or 3/day)
        if random.random() < 0.15:
            print("Randomly skipping this slot for natural human-like cadence.")
            return
        delay_sec = random.randint(300, 5400)  # 5 to 90 minutes random jitter
        print(f"Sleeping {delay_sec}s ({delay_sec // 60}m) for anti-bot randomization...")
        time.sleep(delay_sec)

    with open("posted.json", "r", encoding="utf-8-sig") as f:
        posted = set(json.load(f))

    videos = sorted(f for f in os.listdir("output_videos") if f.endswith(".mp4"))
    remaining = [v for v in videos if v not in posted]

    if not remaining:
        print("All 64 videos have been posted! Nothing left to do.")
        return

    video = remaining[0]
    video_url = f"https://raw.githubusercontent.com/{GITHUB_REPO}/{BRANCH}/output_videos/{urllib.parse.quote(video)}"
    caption = f"{random.choice(CAPTIONS)}\n\n{' '.join(random.sample(HASHTAGS, k=random.randint(6, 9)))}"

    print(f"Posting {video} ({len(remaining)} remaining)...")
    print(f"Video URL: {video_url}")

    # 1. Create Reel container
    create_url = f"https://graph.instagram.com/v21.0/{IG_USER_ID}/media"
    container = api_request(create_url, {
        "media_type": "REELS",
        "video_url": video_url,
        "caption": caption,
        "share_to_feed": "true",
        "access_token": IG_ACCESS_TOKEN,
    })
    creation_id = container["id"]
    print(f"Created container: {creation_id}")

    # 2. Poll container status until FINISHED
    status_url = f"https://graph.instagram.com/v21.0/{creation_id}?fields=status_code,status&access_token={urllib.parse.quote(IG_ACCESS_TOKEN)}"
    for attempt in range(30):
        time.sleep(10)
        status = api_request(status_url)
        code = status.get("status_code")
        print(f"Status check {attempt + 1}: {code}")
        if code == "FINISHED":
            break
        if code == "ERROR":
            print(f"Container error: {status}", file=sys.stderr)
            sys.exit(1)
    else:
        print("Timed out waiting for container to finish.", file=sys.stderr)
        sys.exit(1)

    # 3. Publish Reel
    publish_url = f"https://graph.instagram.com/v21.0/{IG_USER_ID}/media_publish"
    result = api_request(publish_url, {
        "creation_id": creation_id,
        "access_token": IG_ACCESS_TOKEN,
    })
    print(f"Published Reel ID: {result.get('id')}")

    posted.add(video)
    with open("posted.json", "w", encoding="utf-8") as f:
        json.dump(sorted(posted), f, indent=2)


if __name__ == "__main__":
    main()
