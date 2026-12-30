# Sound design of EP001 (V2)
All sounds are computed by `backend/cinema/sound.py` and `compose.py` from tones and noise. No recording, sample or music is used, so there is no licence of others. The sounds are staging (DRAMATIZED); each one belongs to a stored event.

| Sound | Meaning | Events |
|---|---|---|
| Drops that slow down | The stock of a spring reaches 0 | 77134, 77352, 77762, 78150, 78523, 82199 |
| Soft rustle | 083 collapses | 78810, 82140 |
| One drop | A gift of water is recorded | 80312, 99256 |

**Quiet:** the ambience falls by about 12 dB after the opening question, while the answer is given (scene 8), and after the last question.

**Left out on purpose:** music, transition sounds, footsteps, voices of residents, a sound for each of the 54 collapses, and any sound in the fast part of scene 7, where 083 also collapses once.

**Checked by the program:** kind and event against the database, start within one frame of the picture, no sound without an event, peaks and drop-outs. With narration also: speech at least 15 dB above everything else.
**Not checked:** how it sounds to a person.
