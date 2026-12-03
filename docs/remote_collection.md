# Remote voice collection (sealed test prompts)

Friends record the sealed **test** sentences from their own phone or laptop. The audio lands on this laptop, in
`data/real/test/`, the existing manifest. A small separate server, bound to 127.0.0.1:8020, is reached over HTTPS
through a Cloudflare quick tunnel; browsers refuse the microphone on plain http. **Never run a demo while it is open:
the demo pre-flight fails loudly if the server or any tunnel is running.**

Remote speakers are **S04 onward**. They are never a dev speaker: S01-S03 record **dev** sentences only, in person,
with `/record?part=N&parts=3&split=dev`.

## 1. Install the tunnel (once, in WSL2)

```bash
# with sudo:
curl -fsSL -o /tmp/cloudflared.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
sudo dpkg -i /tmp/cloudflared.deb
# or without sudo:
mkdir -p ~/.local/bin
curl -fsSL -o ~/.local/bin/cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
chmod +x ~/.local/bin/cloudflared
cloudflared --version
```

**Fallback, ngrok** (needs a free account at dashboard.ngrok.com):

```bash
curl -fsSL https://ngrok-agent.s3.amazonaws.com/ngrok.asc | sudo tee /etc/apt/trusted.gpg.d/ngrok.asc >/dev/null
echo "deb https://ngrok-agent.s3.amazonaws.com bookworm main" | sudo tee /etc/apt/sources.list.d/ngrok.list
sudo apt update && sudo apt install ngrok
ngrok config add-authtoken <your-ngrok-token>
```

## 2. Open the collection

```bash
conda activate anpr && cd ~/VirtusaJatayu
python -m scripts.remote_record_server                                # terminal 1: 127.0.0.1:8020, no request logs
cloudflared tunnel --no-autoupdate --url http://127.0.0.1:8020        # terminal 2: prints https://<random>.trycloudflare.com
# fallback instead of cloudflared:   ngrok http 127.0.0.1:8020
```

The tunnel exposes only port 8020, this server. Its only routes are `/r/<token>`, `/r/<token>/prompts` and
`/r/<token>/upload`; the app on :8000 is not reachable through it.

Keep both terminals and the laptop awake (Windows power settings: never sleep on mains) for the whole collection.
**A quick-tunnel address changes every time cloudflared restarts.** If it restarts, the tokens stay valid; send the
links again with the new address.

## 3. Invite speakers

```bash
python -m scripts.make_invites --n 12 --base-url https://<random>.trycloudflare.com
```

- **What each invite gets:** one anonymous speaker id and about 30 sentences (about 10 minutes), balanced across
  language and condition.
- **Coverage:** 12 invites x 30 sentences cover each of the 180 test sentences twice. Fewer invites are refused.
- **Expiry and storage:** invites expire after 72 h (`--hours`). Only token hashes are stored, in
  `data/remote/invites.json`. Links are in `data/remote/invite_links.txt`; **send each one privately, then delete the
  file**. No names, emails or IP addresses are stored anywhere: keep who-is-which-id off this laptop.

## 4. While it runs

```bash
python -m scripts.collection_status          # counts only: per speaker (state, clips/assigned), per prompt
python -m scripts.make_invites --revoke S07  # stop one link (or --revoke <token>)
python -m scripts.make_invites --delete S07  # a deletion request: revoke + remove that speaker's clips (before closing)
python -m scripts.make_invites --discard S07:12  # a wrong take submitted by mistake: set aside S07's 12th clip
```

**A wrong take submitted by mistake:** the page refuses a second take of a submitted sentence. `--discard SPEAKER:N`
takes that speaker's N-th submitted clip (the page's sentence number) out of the manifest. The audio is moved to
`data/remote/discarded/`, not deleted, and is never played. The speaker reloads the page: that sentence comes first
again. This works only before closing.

**Sealed:** no speech recognition runs on these clips, and nothing shows a transcript or result. Do not play or open
them.

## 5. Close

```bash
python -m scripts.close_collection           # revokes every invite, refuses new clips, freezes the manifest hash
```

Stop the server and the tunnel (Ctrl-C in both terminals), then commit `eval/frozen.sha256`. Do **not** create
`eval/real_test_release.json`: that file is the evaluator's.

## Fallback: a phone voice-recorder file

If the page will not work on a friend's phone:

1. Run `python -m scripts.make_invites --sheet S07`. It writes `data/remote/sheet_S07.txt` (their sentences, numbered)
   and `refs_S07.tsv`. Send them the sheet.
2. They record each sentence as its own file, `01.m4a`, `02.m4a` (m4a or mp3), and share the folder. Download it, set
   the paths in `refs_S07.tsv`, then import:

```bash
python -m scripts.import_real --split test --speaker S07 --refs data/remote/refs_S07.tsv --prompt-ids --device phone
python -m scripts.make_invites --revoke S07   # so the same person is not also recorded through the page
```

The import uses the same ffmpeg conversion and the same manifest, recording the codec and device.

## Message to send

> Hi! I'm testing Scribe108, my student project: an offline voice scribe for ambulance notes. Could you record about
> 30 short sentences (about 10 minutes) on your phone or laptop? Open this link in Chrome or Safari, read the consent
> screen, allow the microphone, and read each sentence aloud: **<your link>**
> It's only your voice reading invented sentences. No name or email is needed, and the audio stays on my laptop.
> The link works for 3 days. Thank you!
