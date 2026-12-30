# Changelog

## 0.3.3

Changes requested in the review for the Marketplace catalog:

- The card is no longer copied to your `www` folder. PorchCall serves it itself, and the dashboard resource is moved by itself. You can delete the folder `www/porchcall` that an older version left behind
- `go2rtc.yaml` is only updated or deleted while it is still exactly what PorchCall wrote. If you or another integration changed it, PorchCall leaves it alone and shows under Repairs what to add. A file made by version 0.3.2 or older also counts as changed, because it is not known what was written then

## 0.3.2

First official release. Checked with a real doorbell.

- Very soft speech is kept better: in 0.3.1 the soft start of a word could be taken for silence if you spoke very quietly
- Simpler code, without other changes in how it works. The switch no longer reads the state of version 0.2.0

## 0.3.1

- Less delay from the phone to the door. The doorbell plays everything back to back, so delay that built up once stayed for the whole call. Part of the silence between sentences is now left out, so that the doorbell can catch up. Measured with a simulated doorbell; the buffer of the doorbell itself is unknown
- The log shows how much silence was left out

## 0.3.0

- Much less delay: you hear the visitor about 0.4 seconds later instead of 2 to 3 seconds, and the first sound comes sooner (measured in a test setup). A new camera entity passes on the stream of your doorbell without the detour through FFmpeg
- The card falls back to the camera you chose if the direct route fails
- The log shows which route was used and how much sound was buffered

## 0.2.4

- Fixed: you did not hear the visitor on a phone that only allows sound to start shortly after a tap (seen on an Oppo). If the camera needed more than a few seconds to start, the phone refused the sound for the whole call
- The message that you cannot hear the visitor stays visible as long as that is the case
- `porchcall.ask_assistant` says so when no assistant is chosen, instead of doing nothing
- The log shows why listening failed and how long it took before there was sound

## 0.2.3

- A call always goes first: the assistant stops talking, or thinking, as soon as somebody taps the talk button

## 0.2.2

- Fixed: right after a restart of Home Assistant the card could show "Configuration error" until you refreshed the page. The card is now registered as a dashboard resource and served from the `www` folder, so it is available from the first moment

## 0.2.1

- The on/off state of the assistant is stored right away. It now also survives a power cut, and is known before the first automation runs after a restart

## 0.2.0

- New: an assistant of Home Assistant speaks at the door, with fixed sentences or with a text the AI makes up
- New: on/off button for the assistant on the card, and a switch for automations
- New: actions `porchcall.say` and `porchcall.ask_assistant`
- The assistant may never say that nobody is home: a warning in the settings, a fixed rule for the AI, and a check that blocks common wordings
- The test sound and the assistant do not play while somebody is talking through the doorbell

## 0.1.2

- Fixed: in a normal conversation the card could mistake the answer of the visitor for an echo and turn it down, so that you hardly heard the visitor
- Howling is recognised separately and stopped
- The log shows after each call how the visitor sounded on the phone
- Removed the check whether the test sound was heard: the doorbell filters its own sound out of its microphone, so the result was wrong

## 0.1.1

- The log shows the mean level, refused packets and answered heartbeats

## 0.1.0

First version, developed by Jazkaloo and Claude.

- Talk with the visitor at an Aqara G410 from a dashboard, in both directions at the same time
- Reduces howling and echo, and drops audio that arrives too late
- Setup in Home Assistant, with more than one doorbell if you like
- Test sound button, diagnostics and messages in Repairs
- 43 European languages and variants
