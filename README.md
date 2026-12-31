<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Jazkaloo/aqara-g410-two-way-audio/main/custom_components/porchcall/brand/dark_logo@2x.png">
  <img src="https://raw.githubusercontent.com/Jazkaloo/aqara-g410-two-way-audio/main/custom_components/porchcall/brand/logo@2x.png" alt="PorchCall" width="400">
</picture>

# PorchCall

**Two-way audio for the Aqara G410 in Home Assistant**

Talk with the visitor at your **Aqara Doorbell Camera Hub G410** from a Home Assistant dashboard. You hear the visitor and the visitor hears you, **at the same time**. No push-to-talk and no Aqara cloud. Your own Home Assistant assistant can greet the visitor until you take the call.

> **Status: first release.** It works well for us, but has only been tested on one G410. Use it at your own risk. This project is not affiliated with or endorsed by Aqara.

> **Wired power is required.** PorchCall does not work when the G410 runs on batteries, because the doorbell then has no RTSP stream.

## What it does

- A talk button for your dashboard: tap to start, tap again to stop.
- Both directions stay open. The card reduces howling, and the echo you get because the doorbell hears its own speaker.
- Works away from home too, if Home Assistant has a TURN server (see below).
- An **assistant at the door**: your Home Assistant assistant greets the visitor, or speaks sentences you wrote yourself. You turn it on and off on the card, and it stops talking as soon as you take the call.
- A **test sound** button, so you can check the speaker without a phone.
- **Little delay** in both directions, see [Delay](#delay).
- Speaks 43 European languages and variants.
- Reconnects the sound of the visitor by itself when it drops.
- Catches up after a network hiccup, so your voice does not stay behind for the rest of the call.

## Tested with

| | |
|---|---|
| Doorbell | Aqara G410 on mains power |
| Phones | iPhone 17 with iOS 27, Oppo with ColorOS 17 |
| Networks | home Wi-Fi and mobile internet |
| Home Assistant | 2026.12.3 (Home Assistant OS) |
| WebRTC Camera | 3.7.1 (go2rtc 1.10.0) |

Checked at a real front door with the Marketplace package:

- calls in both directions with the iPhone and the Oppo
- the direct route for the sound of the visitor, with both phones
- the shorter delay towards the door, with the iPhone: clear on both sides, no clicks, little delay
- the test sound
- the assistant: it greets the visitor when the bell rings, its on/off button works, and it stops when somebody takes the call

The Aqara G400 is said to use the same voice protocol, but we have not tested it. Reports are welcome.

## Requirements

- Home Assistant 2026.11 or newer, opened over **https** (browsers only allow the microphone there)
- [WebRTC Camera](https://github.com/AlexxIT/WebRTC) by AlexxIT, using its own go2rtc (not an external go2rtc server)
- The doorbell on **wired power**, not on batteries
- RTSP enabled for the doorbell in the Aqara app (only possible on wired power)
- A fixed IP address for the doorbell

## Installation

1. **Camera.** Add the integration *Generic Camera* with the stream address of your doorbell: `rtsp://USER:PASSWORD@192.168.1.50:8554/ch1`. User name and password are in the Aqara app. This camera provides the sound of the visitor.
2. **WebRTC Camera.** Install it from the Marketplace (*Settings > Marketplace*), and restart Home Assistant.
3. **PorchCall.** Search for *PorchCall* in the Marketplace, or open it with this button. Download it and restart Home Assistant.

   [![Open in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Jazkaloo&repository=aqara-g410-two-way-audio&category=integration)

   Not in the search results yet? Choose *Add from link* in the Marketplace, and enter `https://github.com/Jazkaloo/aqara-g410-two-way-audio` with type *Integration*.
4. Go to *Settings > Devices & services > Add integration*, choose **PorchCall** and enter the IP address of the doorbell. Do you have more than one doorbell? Add the integration again for each of them.
5. Press **Test sound** on the device page. You should hear two tones at the door.
6. Add *WebRTC Camera* under *Devices & services* if you have not done that yet, and restart Home Assistant once more.
7. Refresh the page, or close the Home Assistant app completely and open it again, so that it loads the new card. Then add the card **PorchCall button** to your dashboard and choose the camera from step 1.
8. Optional: let an [assistant](#assistant-at-the-door) speak at the door.

If anything is missing, you will see it under *Settings > System > Repairs*.

**You already have a `go2rtc.yaml`?** The integration never changes a file it did not make, and leaves its own file alone as soon as you or another integration changed it. Repairs then shows what you have to add.

**What PorchCall adds to your configuration:** one dashboard resource, and `go2rtc.yaml` if you did not have one. Both are removed when you remove the integration, except a `go2rtc.yaml` that was changed since. In that case, remove the PorchCall lines yourself.

**External go2rtc or Frigate?** Not tested. Copy `talk.py` to a place where that go2rtc can read it, use that path in the line from Repairs, and make sure Python 3 and FFmpeg are available there.

## The card

```yaml
type: custom:porchcall-card
camera: camera.front_door
```

| Option | Default | Meaning |
|---|---|---|
| `camera` | | camera with the sound of the visitor; without it you can talk but not listen |
| `name` | Talk to the visitor | text on the button |
| `language` | language of your profile | language code, for example `en` or `nl` |
| `max_seconds` | `60` | stops the call after this time (5 to 170) |
| `damping` | `true` | reduces howling and echo |
| `show_level` | `false` | shows the level of the visitor, with ↓ while echo is reduced |
| `assistant` | `true` | shows the on/off button of the assistant, once you have chosen one |
| `timer` | | timer that starts again when a call connects |
| `stream` | `porchcall` | the doorbell to talk to; a second doorbell is `porchcall_2` |

[`examples/dashboard.yaml`](examples/dashboard.yaml) shows video and button together, visible only while a timer runs. [`examples/notification.yaml`](examples/notification.yaml) opens that dashboard when you tap a notification.

## Assistant at the door

> [!WARNING]
> **The assistant must never say that nobody is home, that you are away or when you will be back.** That tells a burglar when to come. PorchCall gives the assistant this rule every time and blocks common wordings in many languages, but that is **no guarantee**: an AI can phrase it in a way the check does not know. Fixed sentences are the safest choice.

Go to *Settings > Devices & services > PorchCall > Configure*:

- **Assistant**: one of your own assistants from *Settings > Voice assistants*. PorchCall uses its voice, and its AI if you want a greeting that is different each time.
- **Fixed sentences**: each sentence gets its own button entity. Example: "One moment please."
- **Task for the assistant**: what the AI has to do, for example "Greet the visitor in the style of a butler and ask for a moment of patience."

After that you have:

| | |
|---|---|
| Switch *Assistant at the door* | also on the card. When it is off, the AI says nothing at the door. Fixed sentences keep working. The state is kept after a restart or a power cut |
| Button *Let the assistant speak* | the AI makes up a text and speaks it right away |
| Action `porchcall.ask_assistant` | the same for automations, with `instructions` if you want another task |
| Action `porchcall.say` | speaks the `message` you give |

By itself the assistant says nothing. [`examples/assistant.yaml`](examples/assistant.yaml) lets it greet the visitor when the bell rings.

Good to know:

- The visitor hears the assistant, but the assistant does not hear the visitor. It cannot be talked into opening a door. Never pass on words of a visitor in the instructions.
- If the AI fails, takes longer than 20 seconds or its text is blocked, the first fixed sentence is spoken.
- A call always goes first. The assistant stops as soon as somebody taps the talk button, and does not speak during a call.
- The assistant can know things about your home. PorchCall tells it to keep those to itself, but choose an assistant without access to private data if you want to be sure.
- An AI in the cloud can cost money for each greeting.

## Delay

Home Assistant sends a *Generic Camera* through FFmpeg first. In our test setup the sound then arrived 2 to 3 seconds late, and the first sound took 6 to 8 seconds. PorchCall therefore adds its own camera entity, which passes on the same stream without that detour: 0.4 seconds, and sound after 1 second. Expect a bit more with a real doorbell and mobile internet.

- It finds the *Generic Camera* or *ONVIF* camera with the address of your doorbell by itself. If there is none, the entity is unavailable. The stream address with the password is not stored a second time.
- The card uses it automatically. If it does not work, the card switches to the `camera` you chose.
- Use this entity for the video on your dashboard as well. The picture then takes the same direct route, and the doorbell has to send only one stream.

The other way, from the phone to the door, takes about 0.25 seconds in our test setup, most of it for the AAC audio the doorbell requires. The doorbell adds a delay of its own that we cannot measure. It plays everything back to back, so PorchCall leaves out part of the silence between your sentences to let it catch up. A small delay remains.

## Away from home

The card uses the STUN and TURN servers that Home Assistant offers. With a TURN server, for example the one of Home Assistant Link, you do not have to open a port in your router. Without one, calls may only work at home.

## If something is wrong

- **Start with Test sound.** If you hear it at the door, the doorbell and the address are fine.
- **The card shows "Configuration error" right after installing, updating or restarting:** the dashboard was opened before the integration had started. Refresh the page once, or close the app completely and open it again.
- **Your voice is distorted at the door:** lower the volume of the integration (*Reconfigure*) or the speaker volume in the Aqara app.
- **"Doorbell not reachable":** open Repairs, check the address, and restart Home Assistant.
- **You do not hear the visitor:** the button shows the reason in brackets. Check that the doorbell is on wired power. Check that the camera has sound in Home Assistant. On Android, turn up the volume during the call, because calls have their own volume, and check that the sound does not go to a Bluetooth device. With `show_level: true` the card shows whether sound of the visitor arrives.
- **The assistant says nothing:** check that its button on the card is on, and try the button *Let the assistant speak*. It greets visitors by itself only if you made an automation for it.
- **Log:** `custom_components/porchcall/porchcall.log` contains times and levels, never audio. After each call the phone adds a line that tells how much sound of the visitor it received, how loud that was and what went wrong, if anything. *Download diagnostics* on the integration page includes the last lines, without the address of the doorbell.

## Limitations

- One call at a time for each doorbell.
- The assistant only speaks. It does not hold a conversation with the visitor.
- A small delay towards the door remains, see [Delay](#delay).
- Telephone quality: the microphone goes to the doorbell as 8 kHz audio.
- An iPhone does not let a web page change the volume, so the sound of the visitor is muted briefly while your own echo comes back.
- Does not work on batteries. If the wired power fails and the doorbell switches to its batteries, PorchCall stops working until the power is back.

## How it works

```
microphone > card > WebRTC > go2rtc > talk.py > ffmpeg > doorbell speaker
doorbell microphone > RTSP > camera in Home Assistant > WebRTC > card
assistant or sentence > text-to-speech of Home Assistant > ffmpeg > talk.py > doorbell speaker
```

The voice channel of the doorbell runs on your own network: control on TCP 54324, audio as RTP with AAC (ADTS, 16 kHz) on UDP 54323. `talk.py` describes the packets.

## Developers

- **[Jazkaloo](https://github.com/Jazkaloo)**: idea, requirements and testing at a real front door
- **Claude**, the AI assistant by [Anthropic](https://www.anthropic.com): code and documentation

## Built on the work of

- **[Manama2011](https://github.com/Manama2011)**: [aqara-g400-g410-gegensprechen](https://github.com/Manama2011/aqara-g400-g410-gegensprechen) (MIT). Our script and card started as a rework of this project.
- **[absent42](https://github.com/absent42)**: [aqara-doorbell](https://github.com/absent42/aqara-doorbell) (MIT). Worked out and published the voice protocol of the doorbell.
- **[AlexxIT](https://github.com/AlexxIT)**: [WebRTC Camera](https://github.com/AlexxIT/WebRTC) and [go2rtc](https://github.com/AlexxIT/go2rtc), which carry the calls. They are not included here, you install them separately.

## Related projects

Others work on talking through Aqara doorbells too. We did not use their code, but one of these may suit you better:

- [Aqara Talk](https://github.com/fszalaj/aqara-talk) by [fszalaj](https://github.com/fszalaj): two-way audio for the G410, with Frigate or go2rtc and existing camera cards. The better choice if you use Frigate
- [Aqara Camera 2-Way Audio](https://github.com/absent42/Aqara-Camera-2-Way-Audio) by [absent42](https://github.com/absent42): integration for several Aqara cameras
- [Doorbell Talk Card](https://github.com/eisi484/doorbell-talk-card) by [eisi484](https://github.com/eisi484): live view with a push-to-talk button, tested with a G410
- [Speakeasy](https://github.com/petrouv/ha-speakeasy-card) by [petrouv](https://github.com/petrouv): doorbell and intercom card with push-to-talk

## Join in

Collaborators are welcome, and everybody who has worked on Aqara two-way audio before is warmly invited. You can help with:

- testing on a G400, or on other phones and browsers
- better sound: less echo and less delay
- translations: they were made by Claude and have not been checked by native speakers yet. Corrections are very welcome

Open an [issue](https://github.com/Jazkaloo/aqara-g410-two-way-audio/issues) to report a result or an idea, or send a pull request. Would you like to help maintain the project? Say so in an issue.

Please never post your RTSP password or a stream address that contains it.

The people and projects named above do not endorse or support this project.

## Changes

See [CHANGELOG.md](CHANGELOG.md).

## License

MIT, see [LICENSE](LICENSE).
