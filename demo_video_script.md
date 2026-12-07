# BoloRegister: 2-minute demo video script

## Before you record

Record in desktop Chrome on your own machine, so a slow network or a sleeping server cannot spoil the take. Rehearse the whole run twice; it should finish under 2 minutes.

1. Start the app: `PORT=8001 docker compose up -d --build`, then open http://localhost:8001 in Chrome.
2. Make it look like a phone: open DevTools (Cmd+Option+I), turn on the device toolbar (Cmd+Shift+M), pick a phone around 390 px wide, and undock DevTools into its own window so it stays out of the shot.
3. Allow the microphone once before you record: tap the mic, say a test sentence, then sign out.
4. Start clean: sign in on camera with a worker ID you have not used yet, such as `asha010` (PIN `1234`), so the home screen starts at 0 visits.
5. Keep the DevTools window handy for the offline beat: its network dropdown (No throttling / Offline) is in the device toolbar.
6. Recorder: QuickTime (File > New Screen Recording) or OBS, with your microphone on for the voiceover. Record in a quiet room.
7. Have the two sentences you will speak in front of you:
   - English: “Sunita, 7 months pregnant, BP 150 by 100, weight 52, no, 58 kg, Hb 9.5, swelling on face, Td 2 given”
   - Hindi: “पूजा, पति रमेश, उम्र 17 साल, 8 महीने, बीपी 150/100, Hb 9.5, चेहरे पर सूजन, तेज़ सिरदर्द”

If the speech service mishears a word, keep going: the transcript box is editable, and fixing a word on camera shows that the worker stays in control.

## The script (2:00)

Eight shots. The two sentences you speak into the mic carry the demo; the voiceover only explains what the viewer just saw. Both sentences were checked against the parser: they fill the fields and raise the flags named below.

| Time | On screen | Say |
| --- | --- | --- |
| 0:00–0:12 | README banner on GitHub, animating | “India has 23.7 lakh ASHA and Anganwadi workers. They spend hours every week copying visit details into registers and apps. BoloRegister lets them just say the visit.” |
| 0:12–0:24 | Sign-in screen with the 10 language tiles. Type `asha010` and `1234`, tap Sign in. | “It opens in English, with 10 Indian languages one tap away. I’ll sign in as an ASHA.” |
| 0:24–0:48 | Tap Record a visit, tap the mic once, speak the English sentence, tap the mic to stop. Live caption and voice meter move as you talk. | “I tap the mic and talk the way she would, pauses and all.” Then speak: “Sunita, 7 months pregnant, BP 150 by 100, weight 52, no, 58 kg, Hb 9.5, swelling on face, Td 2 given.” |
| 0:48–1:03 | The filled row and three flags: High BP, Moderate anaemia, Danger signs. Scroll slowly through the form. | “The register row fills itself. I said 52, corrected it to 58, and it kept 58. It also flags high BP, anaemia and a danger sign, and tells her what to do: refer to the PHC today.” |
| 1:03–1:15 | In DevTools set the network to Offline, tap Save visit (toast: saved on this phone), then set it back to No throttling (toast: back online, syncing). | “Villages lose network, so I’ll save offline. The visit stays on the phone and syncs by itself when the network is back.” |
| 1:15–1:40 | Header language button > हिन्दी. Record a visit, tap the mic, speak the Hindi sentence, stop. Flags appear in Hindi, including the age flag. | “Now the same visit in Hindi.” Then speak: “पूजा, पति रमेश, उम्र 17 साल, 8 महीने, बीपी 150/100, Hb 9.5, चेहरे पर सूजन, तेज़ सिरदर्द.” Then: “Every screen and every flag is in her language. It even catches that she is only 17.” |
| 1:40–1:50 | Back, then Open register. Show the table, point at Print and Download CSV. | “Every visit lands in the register she already keeps, ready to print or download.” |
| 1:50–2:00 | GitHub README, scrolled to “Run it (one command, no keys)”. | “No API keys, one docker compose command, and tested with 200 workers at once. BoloRegister: speak the visit, and the register fills itself.” |

With time to spare, add one beat after 0:48: say a wrong word, then “scratch that”, and show that the last part disappears.

## Upload

Upload as **Unlisted** (the rules allow public or unlisted), check it plays in a private window, and paste the link into the submission form. If your Render link is live by then, add it under the GitHub line.

**Title:** BoloRegister: a voice register for ASHA and Anganwadi workers (Build for Bharat, Round 2)

**Description** (the timestamps become YouTube chapters):

```
BoloRegister is a voice-first register for India's ASHA and Anganwadi workers. Say the home visit once, in your own language, and the register row fills itself, with risk flags for high BP, anaemia, danger signs and malnutrition. Visits save offline and sync later. It runs with one docker compose command and no API keys.

Code: https://github.com/KartikGupta2007/BoloRegister
Built for Build for Bharat, Round 2 (Scaler x Wispr Flow).

0:00 The problem
0:12 10 languages, sign in
0:24 Speak a pregnancy visit
0:48 Register row and risk flags
1:03 Save offline
1:15 The same visit in Hindi
1:40 The register: print and CSV
1:50 Run it yourself
```
