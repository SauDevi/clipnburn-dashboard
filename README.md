# clipnburn-dashboard
## Website download

`clipnburn-beta/build_render.py` reads the release the ClipNBurn apps are offered, checks its signature and the complete installer, and only then builds the page with that version. If a check fails, no installer is offered and the button leads to the email form. `/build-status.txt` on the site says what happened.
`supabase/functions/clipnburn-download` lets the open page pick up a newer release without a new build. Deploy it with "Verify JWT" switched off.
