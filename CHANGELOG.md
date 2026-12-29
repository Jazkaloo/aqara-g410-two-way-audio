# Changelog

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
