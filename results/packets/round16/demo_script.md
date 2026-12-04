# 90-second demo: two patients, siren noise

**Setup.** Wi-Fi off (`docs/wifi_off_checklist.md`). Start the app, open **Hands-free**. Two readers, one laptop microphone, a siren recording playing quietly from a second device. Rehearse once with the same room and microphone: recognition of "IM" and "IV" is the weakest point.

| Time | Action / line | Speaker | Expected |
|---|---|---|---|
| 0:00 | Press **Space**, read the consent notice, "I understand" | A | recording |
| 0:05 | "Patient one is a sixty year old with chest pain." | A | transcript only |
| 0:10 | "Give aspirin 300 milligrams orally." | A | patient 1, carried over, ordered |
| 0:15 | "Aspirin 300 milligrams orally given." | B | merged into it: given |
| 0:20 | "Can you grab the stretcher from the back." | B | no entry |
| 0:25 | "Over here, patient two fell from a ladder." | A | patient 2 |
| 0:30 | "Morphine 5 milligrams IV given." | A | patient 2, carried over |
| 0:36 | "Do we have more adrenaline in the bag?" | B | may appear as an empty, flagged entry: reject it on screen |
| 0:42 | "Patient two, tourniquet applied to the left leg." | A | patient 2, intent unclear |
| 0:48 | "Both patients get paracetamol 1 gram IV." | B | **Unassigned** |
| 0:55 | "Patient one, ondansetron 4 milligrams IV." | A | patient 1, intent unclear |
| 1:02 | Press **End** | A | review screen |
| 1:08 | Show Unassigned first; Confirm is disabled. Press **▶ Hear it** | | |
| 1:15 | Assign it to patient 1, set **given**, **Confirm** | | |
| 1:22 | Open patient 2's PDF: UNCONFIRMED, intent, patient basis | | |
| 1:28 | Open the incident timeline PDF; Audit tab, verify the chain | | |

**If something is misheard**, say so and fix it in review: that is what the review screen is for. Do not claim accuracy from the demo.

The same lines exist as a synthetic recording for rehearsal: `python -m datagen.scenes --demo` writes `data/scenes/dev/demo-two-patients.wav` (about 70 s, siren at 10 dB).
