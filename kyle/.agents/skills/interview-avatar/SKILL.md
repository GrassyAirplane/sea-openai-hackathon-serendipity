---
name: interview-avatar
description: Turn a participant-approved SIA selfie or recorded interview into an OpenAI modeling reference, fitted Worldbox GLB, Blender scene and portrait preview using Kyle’s avatar backend.
---

Use Kyle’s studio for a browser session, or the authenticated job API for a server integration. Setup and the request contract are in [TEAM_API.md](../../../backend/TEAM_API.md#interview-avatars).

1. Use the participant’s selected recording or approved selfie and their permission to send a portrait to OpenAI. For a recording, the worker selects and crops a single-face frame locally. Submit the media bytes and keep one UUIDv4 idempotency key per attempt.
2. Poll the returned status URL. A network interruption can be retried using the same bytes and key. A failed job reports the reason. Creating a new job can incur another image edit charge.
3. At completion inspect the modeling reference and the rendered preview together. Check the resemblance, hairline, closed lips, and jaw-to-collar fit. The worker approximates the rear cranium and uses the charcoal hoodie rig and its wider neck. Verify an unusual side profile in Blender.
4. Use the GLB for Worldbox and the packed Blender scene for adjustments. Keep participant media and generated assets in private storage. Stage only code and instructions when sharing the workflow.
