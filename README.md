# LedFx · Snapcast · Squeezelite

> **Part of the [Home Audio Stack](https://github.com/shuricksumy/home-audio-stack)** — Music Assistant → Snapcast → PipeWire, into USB DACs, Bluetooth speakers and LED strips. That page maps how these projects fit together.

> [!IMPORTANT]
> **This image now has LedFx 3**, as a release candidate until 3.0.0 is out. Coming from LedFx 2?
> Read [Moving from LedFx 2 to 3](#-moving-from-ledfx-2-to-3) before you update, or stay on LedFx 2 with
> the tag `ledfx-2`.
>
> **For Home Assistant, use LedFx's official integration:**
> [LedFx/home-assistant-integration](https://github.com/LedFx/home-assistant-integration).

[![Build_Push_Scan](https://github.com/shuricksumy/ledfx-snapcast-docker/actions/workflows/build.yml/badge.svg)](https://github.com/shuricksumy/ledfx-snapcast-docker/actions/workflows/build.yml)

A multi-arch (amd64/arm64) Docker image on Debian 13 (Trixie) that makes your LEDs dance to whatever [**Music Assistant**](https://www.music-assistant.io/) is playing — with no sound card, no `snd-aloop`, and nothing installed on the host.

![The control panel](docs/panel.png)

*Start, stop and restart each process, read its logs and edit its parameters from a browser — no
container recreate.*

## ✨ What you get

|  | |
| :-- | :-- |
| 💡 **The room becomes the party** | Strips and matrices react to whatever is playing anywhere in the house. |
| 🚫 **No `snd-aloop`, no sound card** | Everything happens inside the container. The host is not modified at all. |
| 🎛️ **A panel, not a redeploy** | Start, stop and restart each process, read its logs and change its settings in a browser. |
| 🔌 **Both transports** | A Squeezelite player and a Snapcast client can feed it, together or separately. |

**Running more than one room?** The [Home Audio Stack](https://github.com/shuricksumy/home-audio-stack) has a [complete compose file](https://github.com/shuricksumy/home-audio-stack/tree/main/examples) with this image alongside the others.

## 🎯 Why this exists

[**Music Assistant**](https://www.music-assistant.io/) is the library and streaming brain — Spotify, Plex, local files, radio — and Home Assistant drives it. [**LedFx**](https://ledfx.app/) is the other half of the fun: it turns music into real-time effects on WLED strips and E1.31 controllers.

The problem is in between. **LedFx has to *hear* the music**, and it does that by opening an audio input device. On a headless server, or inside Docker, there is no sound card to open — so the usual advice is to load the `snd-aloop` kernel module on the host, wire an ALSA loopback, and hope the routing survives a reboot.

**This image removes that whole layer.** It runs a headless PulseAudio *inside* the container and plugs a Music Assistant player straight into it — [Squeezelite](https://github.com/ralph-irving/squeezelite), [Snapclient](https://github.com/snapcast/snapcast), or both at once. LedFx listens to that sink's monitor. The host never knows any of it is happening.

```mermaid
flowchart LR
    subgraph MA["🎵 Music Assistant"]
        LIB["Spotify · Plex<br/>local library · radio"]
        LIB --> SQP["Squeezelite provider<br/>slimproto :3483"]
        LIB --> SNP["Snapcast provider<br/>:1704"]
    end

    subgraph IMG["🐳 this image — ROLE=ledfx-suite"]
        SQ["squeezelite"] --> PA["headless<br/>PulseAudio"]
        SC["snapclient"] --> PA
        PA --> LX["LedFx<br/>:8888"]
    end

    SQP --> SQ
    SNP --> SC
    LX --> LED["💡 WLED · E1.31<br/>LED strips"]
    SNP -. "same audio, other rooms" .-> ROOMS["kitchen · lounge<br/>real speakers"]

    style IMG stroke-width:3px
```

## 🖥️ Control panel

Every supervised process — PulseAudio, Snapclient, Squeezelite, LedFx — can be started,
stopped and restarted from a browser on **port 8080**, with its last 200 log lines and its
parameters editable in place. Changing a parameter restarts only the service it belongs to;
nothing here requires recreating the container.

```yaml
ports:
  - "8080:8080"     # panel
  - "8889:8888"     # LedFx's own UI
volumes:
  - ./data/ledfx-config:/config    # chown -R 1000:1000 this first
environment:
  - ADMIN_USER=admin               # optional; without ADMIN_PASSWORD the
  - ADMIN_PASSWORD=change-me       # panel is open to anyone who can reach it
```

The environment variables in your compose file **seed** `/config/services.json` on first
boot. After that the file wins, so a value you change in the panel is not reverted by a stale
compose file on the next restart — *Reset to env* in the parameters dialog goes back the other
way. Without the `/config` mount the file is written inside the container and lost on recreate.

| Variable | Description | Default |
| :--- | :--- | :--- |
| **PANEL_PORT** | Port the panel listens on | `8080` |
| **PANEL_ENABLED** | Set `false` to run headless, exactly as before the panel existed | `true` |
| **ADMIN_USER** / **ADMIN_PASSWORD** | Basic auth. No password = no auth | — |

The panel runs inside the supervisor process, so it is the services' own parent — that is what
lets it signal them. It also serves correctly behind Home Assistant Ingress, calling its API
relative to the document rather than from `/`.

### Put the panel in the Home Assistant sidebar

Home Assistant names a sidebar entry from its own config, not from the page — leave `title` out
and you get the bare URL. In `configuration.yaml`:

```yaml
panel_iframe:
  ledfx_panel:
    title: "LedFx Panel"
    icon: mdi:led-strip-variant
    url: "http://192.168.1.50:8080"
    require_admin: true
```

Set `ADMIN_PASSWORD` if you do this — an iframe panel is reachable by anyone who can reach the
port, whatever Home Assistant's own login says.

### Configure it in the browser, or in compose — your choice

**No environment variables at all is a valid setup.** Start the container, open the panel, fill
things in. PulseAudio, LedFx and Squeezelite come up on their defaults (Squeezelite discovers a
server on the LAN), and Snapclient waits, showing *"set the Snapserver host first"* rather than
crash-looping against an address nobody gave it. Fill the host in, press Start.

**If you do set environment variables**, they seed `/config/services.json` on first boot. From
then on **the file is authoritative** — the panel is where you change things, and a stale compose
file cannot quietly undo an edit. *Reset to env* in the parameters dialog discards the file and
takes the environment again.

---

## 🎛️ Use it with Music Assistant

Add the container as a player, group it with your real speakers, and the LEDs follow the house. Both routes work at the same time — pick per source, or run both and disable one.

**Squeezelite — the flexible one.** Music Assistant ships a full SlimProto implementation as its [Squeezelite provider](https://www.music-assistant.io/player-support/squeezelite/), and it renegotiates to each track's native sample rate (44.1 kHz stays 44.1 kHz). Add the provider in `SETTINGS → PLAYER PROVIDERS → ADD A NEW PROVIDER → Squeezelite`, then point this container at the MA host:

```yaml
environment:
  - ROLE=ledfx-suite
  - SQUEEZELITE_NAME=Squeez-LedFx          # the name you will see in MA
  - SQUEEZELITE_SERVER_PORT=192.168.1.50:3483   # your Music Assistant host
  - SQUEEZELITE_MAC=72:23:98:63:08:13      # fixed MAC = stable player identity
```

**Snapcast — the synchronised one.** MA's [Snapcast provider](https://www.music-assistant.io/player-support/snapcast/) ships a built-in Snapserver and keeps every room sample-accurate, at one fixed rate for all clients (48 kHz by default):

```yaml
environment:
  - ROLE=ledfx-suite
  - SNAP_HOST=192.168.1.50                 # your Music Assistant host
  - SNAP_CLIENT_ID=Snap-LedFx
```

LedFx is then on port `8888` — add your WLED devices there, pick an effect, and press play in Music Assistant.

> **Reaching LedFx by a domain name** (say `ledfx.example.com` behind a reverse proxy): since LedFx 2.2.0 it answers 403 to any host name it does not recognise. IP addresses, bare host names and `.local` / `.lan` / `.home.arpa` names work as before; anything else must be added to `allowed_hosts` in LedFx's `config.json` (under `/home/ledfx/.ledfx`), e.g. `"allowed_hosts": ["ledfx.example.com"]`.

> **If the LEDs run slightly ahead of the speakers**, that is the container's ~10 ms audio path beating a real DAC's output latency. Trim it with the per-player sync offset in Music Assistant or LMS. `PULSE_LATENCY_MSEC` controls the other direction — see [Environment Variables](#-environment-variables).

---

## 🏠 Your lights in Home Assistant

Want to switch the lights, choose effects and start scenes from Home Assistant? Use the
**[official integration](https://github.com/LedFx/home-assistant-integration)** by the LedFx team. It needs
LedFx 3, which this image has, and Home Assistant 2026.11 or newer.

1. In the Marketplace (HACS), add `https://github.com/LedFx/home-assistant-integration` as a custom repository,
   install it, and restart Home Assistant.
2. Go to **Settings → Devices & services → Add integration → LedFx**.
3. Enter the address of the machine that runs this container, and the port you published for LedFx's own page:
   `8888`, or `8889` with the compose file in this repository. Not the port of the panel.

Each light of LedFx becomes a light in Home Assistant, with its effects and presets.

Do you use [hass-ledfx](https://github.com/shuricksumy/hass-ledfx)? That one is for LedFx 2. Its README says
[how to move](https://github.com/shuricksumy/hass-ledfx#moving-to-ledfx-3-and-the-official-integration).

---

## 🔀 Moving from LedFx 2 to 3

LedFx 3 converts your settings when it first starts. Your lights, presets and scenes stay, but LedFx 2 can't
use the converted settings, and **every light gets a new id**. In Home Assistant they are new entities.

**Before you update**, stop the container and copy its settings:

```bash
docker compose stop ledfx
cp -a data/ledfx data/ledfx-before-3
docker compose pull ledfx && docker compose up -d ledfx
```

**To go back**, set the image to `ghcr.io/shuricksumy/ledfx-snapcast-docker:ledfx-2`, put the copy back in place
of `data/ledfx`, and start the container again. Without a copy, LedFx 3 leaves one of its own in `data/ledfx`,
named `config_backup_VERSION_<date>.json`: copy that over `config.json`.

What else is new or gone is in [LedFx's notes on 3.0.0](https://docs.ledfx.app/en/latest/release_notes/3.0.0.html).

| Tag | LedFx |
| :--- | :--- |
| `latest` | 3: the newest candidate until 3.0.0 is out, then the newest finished release |
| `ledfx-3.0.0rc1` | Exactly that version |
| `ledfx-2` | The newest 2.x, rebuilt every week |

---

## ✅ What this image is

One thing: **the visualiser**. It runs PulseAudio, Snapclient, Squeezelite and LedFx together, so
LedFx can hear whatever Music Assistant is playing.

Two roles that used to live here have moved to the projects that do them properly:

| Was | Now |
| :--- | :--- |
| `ROLE=snapclient` — a hardware player on ALSA | [**pipewire-snapclient**](https://github.com/shuricksumy/pipewire-snapclient) — native PipeWire, so the DAC follows the source rate |
| `ROLE=snapserver` — a standalone Snapcast server | [**pipewire-snapclient**](https://github.com/shuricksumy/pipewire-snapclient), or Music Assistant's own built-in Snapserver |

Setting either still starts the container, logs where the job went, and exits — it does not fail
silently. See also [**pipewire-squeezelite**](https://github.com/shuricksumy/pipewire-squeezelite)
for Squeezelite on PipeWire at up to 384 kHz and DSD.

---

## 🔧 Environment Variables

**All optional** — they seed the panel's config on first boot; the panel owns them afterwards.

| Variable | Description | Default |
| :--- | :--- | :--- |
| **SNAP_HOST** | IP or hostname of the Snapserver. Unset leaves Snapclient stopped until you set it in the panel | — |
| **SNAP_CLIENT_ID** | Unique name/ID for the Snapclient instance | `LedFx-Node` |
| **SNAPCLIENT_LEDFX_ENABLED** | Enable/Disable internal Snapclient in `ledfx-suite` | `true` |
| **SQUEEZELITE_LEDFX_ENABLED** | Enable/Disable internal Squeezelite in `ledfx-suite` | `true` |
| **SQUEEZELITE_NAME** | Name of the player as it appears in LMS | `LedFx` |
| **SQUEEZELITE_MAC** | Fixed MAC address for persistent LMS settings | - |
| **SQUEEZELITE_SERVER_PORT** | Direct `IP:Port` for LMS (skips discovery) | - |
| **SQUEEZELITE_OUTPUT** | PulseAudio sink for Squeezelite (`default` = server default sink) | `default` |
| **PULSE_LATENCY_MSEC** | PulseAudio buffer for clients that don't request one (Squeezelite). Also sets how granular the sink monitor LedFx reads is — PulseAudio's own default of 2000 ms leaves Squeezelite seconds behind synced players and updates the effects only ~twice a second. Raise it only if a slow host breaks the audio up | `10` |
| **EXTRA_ARGS** | Raw flags appended to LedFx's command line | - |

---

## 🔒 Running unprivileged

The container **runs as UID/GID 1000**, not root. Two things follow from that:

* Bind-mounted directories must be writable by that UID — `chown -R 1000:1000 <dir>` on the host, or override with `user: "<uid>:<gid>"` in compose.
* The LedFx config lives at **`/home/ledfx/.ledfx`**, not `/root/.ledfx`. Upgrading from before v1.0.0 means moving that mount and chowning the directory:

```bash
sudo chown -R 1000:1000 ./data/ledfx
# volumes: - ./data/ledfx:/home/ledfx/.ledfx
```

That applies to both mounts: `/home/ledfx/.ledfx` for LedFx's own state and `/config` for the panel's parameters. No sound card is passed in, so there is no `/dev/snd` or `audio` group to think about — the container's audio never leaves it.

---

## ♻️ How the image stays current

Nothing is vendored in this repo. Every build resolves its dependencies fresh:

* **Snapcast** — the `snapclient` `.deb` package is downloaded from the [upstream release](https://github.com/badaix/snapcast/releases) during the build and verified against the sha256 digest GitHub publishes for each asset. `--build-arg SNAPCAST_VERSION=v0.35.0` pins a specific release; the default `latest` follows upstream.
* **LedFx** — installed from PyPI; `--build-arg LEDFX_VERSION=3.0.0rc1` pins it. A new LedFx 3 gets an image within hours. [The tags](#-moving-from-ledfx-2-to-3) say which one is inside.
* **Squeezelite** — git submodule; the *Check and Update Submodules* workflow opens a PR when upstream moves.
* **Debian base** — the image is rebuilt every Monday, and a Trivy scan (fixable CRITICAL/HIGH only) publishes to the repository's Security tab.

---

## 📡 Full example

The container starts a headless PulseAudio, routes Squeezelite and Snapclient into it, and lets
LedFx listen to that sink's monitor. With no sound card present PulseAudio provides a dummy sink.
**No host kernel modules (`snd-aloop`) required.**

```yaml
services:
  ledfx_visualizer:
    image: ghcr.io/shuricksumy/ledfx-snapcast-docker:latest
    container_name: ledfx_visualizer
    restart: always
    network_mode: host          # panel on :8080, LedFx on :8888
    environment:
      # All optional - the panel can set every one of these. They seed
      # /config/services.json on first boot, and the file wins afterwards.
      - SNAP_HOST=192.168.111.111
      - SQUEEZELITE_NAME=LedFx-Vibe
      - SQUEEZELITE_SERVER_PORT=192.168.111.111:3483
      - SQUEEZELITE_MAC=72:23:90:63:08:66
      # - ADMIN_USER=admin        # without ADMIN_PASSWORD the panel is open
      # - ADMIN_PASSWORD=change-me
    user: "1000:1000"
    security_opt:
      - no-new-privileges:true
    volumes:
      # LedFx's own state: effects, devices, scenes
      - ./data/ledfx:/home/ledfx/.ledfx
      # Parameters edited in the panel. Without this they are lost on recreate
      # and the environment above seeds them again.
      - ./data/ledfx-config:/config
```

Both directories must be writable by uid 1000, or the container cannot save anything:

```bash
mkdir -p data/ledfx data/ledfx-config && sudo chown -R 1000:1000 data
docker compose up -d
```
