# Netlify Functions and platform limits

**Sources (official docs, retrieved Dec 2026):**
- https://docs.netlify.com/build/functions/overview/
- https://docs.netlify.com/build/functions/get-started/
- https://docs.netlify.com/build/configure-builds/overview/#build-limits
- https://www.netlify.com/pricing/

- **Functions languages:** TypeScript, JavaScript and Go only. **No Python.** This project uses **no** Functions.
- Function limits (reference only): 1024 MB default memory, 60 s synchronous execution limit; background functions up to 15 min.
- **Build timeout:** 15 minutes by default (can be raised by Netlify support). Target < 10 min total.
- Free plan is credit-based (builds/deploys, bandwidth, requests consume credits). Large model files cost bandwidth on every first visit; cache headers help repeat visits.
- Large static files: deploy one ONNX pair early (week-1 spike) to confirm upload and serving limits; ship only one precision per model.
