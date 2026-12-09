# The third family's reading: W30 (Training 4's letters, checkpoint 100's letters) and W20 (the evened pairs), 9 December

On Welt's word in the PC session, 9 December: "better work with anti-gravity and not with Astra. Anti-gravity is neon." Read by Neon, the model Welt calls by that name in his Antigravity app (Gemini family; its exact name is kept out of the repository, as for arm F). Named `family3` here because `family2` is Astra's family (W19).

- **One fresh Antigravity conversation for each folder,** model setting "pro". Its message was one line naming its folder (a copy outside the repository, `~/hegel-eval/w30-neon/<set>/rN` or `rerun/<set>/rN`), then that folder's `PROMPT.md` whole. The packets are from main `50cea5fb`.
- **Weaker isolation than W19.** Antigravity offers no folder sandbox or network switch from its command line. Each conversation was told to stay in its folder, as `PROMPT.md` says. Antigravity may carry knowledge between Welt's conversations, and Neon has worked on this project before (Gemini's audit of Training 4's night, 4 December). It never held the keys, which stay outside the repository.
- **Reruns, never for what was answered.**
  - c100 r1: the first conversation was void. The command shell cut its message after the folder line.
  - c100 r2, c100 r4, t4 r4 and even r6: the first runner checked the answer file while Neon was still writing it, cleared the folder and started again, twice each. None of those eight conversations finished. Each folder was then run once more in a fresh folder under `rerun/`, waiting for the file to stop growing: ALL OK.
- **Astra's start the same morning was stopped** on Welt's word, after c100 r1 and r2 (ALL OK). Those two files are neither read nor pushed.
- **Not read** by the one who started them: neither the texts nor the answers.

```
[2026-12-09T10:41:16] c100 r1: a first conversation 8c04c705-5da8-4d0f-8fdc-a31da4730484 got only the folder line (cmd cut the newlines): void, not a reading
[2026-12-09T10:47:00] c100 r1: conversation f7f85f6f-791e-4e0d-8ad0-d950f6c6fc5b, check: ALL OK
[2026-12-09T10:48:03] W30 by Neon continues; packets from main 50cea5fb; c100 r1 done by hand (conversation f7f85f6f-791e-4e0d-8ad0-d950f6c6fc5b, ALL OK)
[2026-12-09T10:48:04] c100 r2: conversation 613d2ef7-0037-4aee-8ccc-69baed4827be (try 1)
[2026-12-09T10:51:47] c100 r2: check: pair ids differ: 18 lines for 43 pairs, or another order
[2026-12-09T10:51:47] c100 r2: conversation 0719ff38-3008-45a5-a300-1e46a06576eb (try 2)
[2026-12-09T10:53:24] c100 r2: check: pair ids differ: 15 lines for 43 pairs, or another order
[2026-12-09T10:53:24] c100 r3: conversation 01302a74-5e69-4df3-b5b4-3f64b6d5bbe9 (try 1)
[2026-12-09T10:58:38] c100 r3: check: ALL OK
[2026-12-09T10:58:38] c100 r4: conversation ae8b5df8-c9e8-4f10-a693-ca672d439cb9 (try 1)
[2026-12-09T11:02:46] c100 r4: check: pair ids differ: 17 lines for 43 pairs, or another order
[2026-12-09T11:02:46] c100 r4: conversation 4e4ac9ec-a074-42b3-8f91-0802efcb4f75 (try 2)
[2026-12-09T11:03:58] c100 r4: check: pair ids differ: 14 lines for 43 pairs, or another order
[2026-12-09T11:03:59] t4 r1: conversation bd58288c-438a-4e1f-9974-6c2c6302f764 (try 1)
[2026-12-09T11:08:54] t4 r1: check: ALL OK
[2026-12-09T11:08:55] t4 r2: conversation c3d14731-b6b3-4318-912e-78434de9085e (try 1)
[2026-12-09T11:14:45] t4 r2: check: ALL OK
[2026-12-09T11:14:45] t4 r3: conversation 286382ea-297a-4001-b1e6-087c3aa54d0e (try 1)
[2026-12-09T11:19:28] t4 r3: check: ALL OK
[2026-12-09T11:19:29] t4 r4: conversation e1967bc1-1f6e-4229-8436-1776c1dd0c15 (try 1)
[2026-12-09T11:22:48] t4 r4: check: pair ids differ: 17 lines for 43 pairs, or another order
[2026-12-09T11:22:48] t4 r4: conversation f5af3d0b-d767-422c-bcc2-fdf7d0e5777d (try 2)
[2026-12-09T11:24:13] t4 r4: check: pair ids differ: 13 lines for 43 pairs, or another order
[2026-12-09T11:24:13] even r1: conversation bb6f8f12-b90e-4e01-a3c7-15c22d15f02d (try 1)
[2026-12-09T11:26:20] even r1: check: ALL OK
[2026-12-09T11:26:21] even r2: conversation b92c6a26-5a6c-4e05-b916-489f059a121c (try 1)
[2026-12-09T11:28:45] even r2: check: ALL OK
[2026-12-09T11:28:46] even r3: conversation 03454a6b-3a64-4516-9755-3c069a6f1f7b (try 1)
[2026-12-09T11:31:29] even r3: check: ALL OK
[2026-12-09T11:31:29] even r4: conversation 8be81d81-675b-4828-9766-9251e14a6a0f (try 1)
[2026-12-09T11:34:18] even r4: check: ALL OK
[2026-12-09T11:34:19] even r5: conversation 24ea8069-1598-46a9-9816-bc420104a01d (try 1)
[2026-12-09T11:37:26] even r5: check: ALL OK
[2026-12-09T11:37:26] even r6: conversation 7384ee40-057d-44ae-a0b0-c4d985e7d3e2 (try 1)
[2026-12-09T11:38:44] even r6: check: pair ids differ: 17 lines for 43 pairs, or another order
[2026-12-09T11:38:45] even r6: conversation f8283ca2-74c5-4fb4-8e1d-d76c04df3492 (try 2)
[2026-12-09T11:39:21] even r6: check: pair ids differ: 26 lines for 43 pairs, or another order
[2026-12-09T11:39:21] W30 by Neon: sessions done
[2026-12-09T11:39:52] rerun of the four folders whose check did not reach ALL OK (the first runner checked before Neon had finished writing and cleared the folder under it); fresh folders under rerun/
[2026-12-09T11:39:53] c100 r2: conversation 729f8291-255b-41ef-b895-6d539e4425fd (try 1)
[2026-12-09T11:47:09] c100 r2: check: ALL OK
[2026-12-09T11:47:09] c100 r4: conversation 6461f91c-7552-4abf-8917-549e73e07018 (try 1)
[2026-12-09T11:52:49] c100 r4: check: ALL OK
[2026-12-09T11:52:49] t4 r4: conversation 1ee3e477-597c-4fde-910b-47f1bf8c3f96 (try 1)
[2026-12-09T12:01:00] t4 r4: check: ALL OK
[2026-12-09T12:01:00] even r6: conversation ec0d177f-fc37-473b-b928-267940714ec7 (try 1)
[2026-12-09T12:04:14] even r6: check: ALL OK
[2026-12-09T12:04:14] rerun done
```

Conversations (set, folder, id):
```
c100 r1 f7f85f6f-791e-4e0d-8ad0-d950f6c6fc5b
c100 r2 613d2ef7-0037-4aee-8ccc-69baed4827be
c100 r2 0719ff38-3008-45a5-a300-1e46a06576eb
c100 r3 01302a74-5e69-4df3-b5b4-3f64b6d5bbe9
c100 r4 ae8b5df8-c9e8-4f10-a693-ca672d439cb9
c100 r4 4e4ac9ec-a074-42b3-8f91-0802efcb4f75
t4 r1 bd58288c-438a-4e1f-9974-6c2c6302f764
t4 r2 c3d14731-b6b3-4318-912e-78434de9085e
t4 r3 286382ea-297a-4001-b1e6-087c3aa54d0e
t4 r4 e1967bc1-1f6e-4229-8436-1776c1dd0c15
t4 r4 f5af3d0b-d767-422c-bcc2-fdf7d0e5777d
even r1 bb6f8f12-b90e-4e01-a3c7-15c22d15f02d
even r2 b92c6a26-5a6c-4e05-b916-489f059a121c
even r3 03454a6b-3a64-4516-9755-3c069a6f1f7b
even r4 8be81d81-675b-4828-9766-9251e14a6a0f
even r5 24ea8069-1598-46a9-9816-bc420104a01d
even r6 7384ee40-057d-44ae-a0b0-c4d985e7d3e2
even r6 f8283ca2-74c5-4fb4-8e1d-d76c04df3492
c100 r2 729f8291-255b-41ef-b895-6d539e4425fd
c100 r4 6461f91c-7552-4abf-8917-549e73e07018
t4 r4 1ee3e477-597c-4fde-910b-47f1bf8c3f96
even r6 ec0d177f-fc37-473b-b928-267940714ec7
```
