# From first draft to released feedback

Choose the setup that fits the exercise. Start with invented documents and a disposable account. This is an independent educational pilot. No student archive, LTI registration or commercial detection service comes with the code.

| Goal | Start here | Data boundary |
| --- | --- | --- |
| Private draft or manuscript | Open index.html on your device | Comparisons use supplied texts. Downloaded reports include the draft. |
| Document inspection, research or local models | [Private server](LOCAL.md) | Source imports persist on that computer. The browser can request a search from a public provider. |
| Teaching, marking and reports | [Classroom service](CLASSROOM.md) | Checkpoints, grades, recordings, aliases and summaries persist in SQLite. |
| Practice offline | Download the repository, extract it and open index.html | Timed answers stay in the current browser profile until cleared. |

## Review a manuscript

1. Enter a draft, choose its language or use **Suggest language**, and check the suggestion. Choose **Translate draft to English** to compare an English translation with English sources. Scoring uses translated positions. Supply an English prompt in this mode.
2. Attach sources or search your authorized local library. Use **Manuscript preset** for an eight-word minimum and exclusions for quotes, abstracts and references. The abstract rule starts at an English Abstract heading and stops at a blank line, Introduction or the end. The custom prompt removes literal case-sensitive occurrences. Check exclusions against the original.
3. **Match categories** lists passages with one or multiple sources. Turn off overlapping links and rerun to show only the first link per span. All sources still contribute to the score and JSON export. Each matched word counts once.
4. Check the coaching panel. Citation cues cover simple parenthesized surname and page or year patterns with one reference per line. They are prompts for APA, Harvard, MLA or Chicago author-date review. They cannot validate a publication, resolve every citation or enforce a complete style guide. Formatting inserts Markdown markers into plain text.

## Inspect trusted documents

Use **Draft coach → Compare with a previous draft**. PDF and DOCX parsing runs on the private server or the loopback classroom pilot with local dependencies. A classroom file import requests consent before parsing. Classroom submissions contain extracted text and a summary. The classroom does not archive the original uploaded binary or send the raw author fields as part of the summary.

- Inspect invisible controls and possible mixed Latin/Cyrillic substitutions in pasted or imported text. Multilingual scripts can require these characters.
- DOCX inspection reads paragraphs and table text, direct white and hidden runs, drawings and available editing minutes. PDF inspection checks common fill operators, invisible text modes and graphic/form operators. These checks can miss inherited formatting, transparency, layout tricks or image-only pages. White text on dark backgrounds can be intentional.
- To transcribe a scan, install Tesseract with English data on PATH. Import a PNG or JPEG of at most 12 megapixels, below 4 MB. For a scanned PDF, first save a page as an image. Graphics flags alone do not identify text.
- For optional CPU speech transcription install faster-whisper and import a PCM WAV up to two minutes and 4 MB. The first request downloads the base model. Check transcriptions by hand. Similarity and model checks operate on the extracted text only. Neither audio nor images are classified for synthetic origin.

## Run a classroom

The pilot prints three instructor keys and three learner keys. Use different browser profiles. Open **Assignment settings and extensions** before anyone submits. The first submission freezes the policy.

- **Class matching** is off by default. When enabled, the server compares final answers only in this room and recalculates when the set changes. It uses Unicode word runs, exact contiguous phrases and simpler English heading rules. Results can differ from browser segmentation. No peer names or matching snippets go to learners through this calculation. Refresh after new finals. No persistent comparison index is built. For no server storage, use the standalone editor and skip submission.
- **Receipts** include the server timestamp, stage, unique paper ID and revision number. Replacement creates a new receipt and overwrites the previous draft or outline. The final is fixed. Receipts are informational JSON files without a digital signature. Instructors can grant a later deadline or submit editor text on behalf of an enrolled code. Under blind marking the instructor works with codes alone.
- **Delayed reports** hides the stored summary and class score from students until their deadline including extensions. Local draft comparisons remain available. Instructors can see the summary immediately. Separate the server class calculation from the self-reported student check.
- **Blind or multiple graders** holds all marks until release. Each grader signs in independently and saves one review per final. Saving again updates that grader’s review. After every final has enough reviews, release closes the room to submissions, reveals identities and publishes the arithmetic mean with individual feedback. Release is final. Confirm extensions have expired before closing. Use the LMS sync button separately for each held or batch grade. With a single non-blind grader, individual returns are immediate.
- **Privacy** concerns remain. Text, times, recordings and small groups can reveal identities. Remove identifying details. Server owners retain access to mappings. Media recording needs permission, a supported codec and a secure context. Request consent and include written equivalents. A local voice is required for spoken feedback.
- **Writing profiles** compare checkpoints within a room. The activity summary includes observed input time capped at 30 seconds per interval, paste events, edit count and tool settings. Drafts of 400 characters or longer with under a minute of observed input or fewer than ten edits get a review cue. Imports and offline work commonly trigger these cues. Browser state is editable. No flag proves authorship, misconduct or intent.
- **Answer grouping** uses whitespace-normalized equality or at least 80% Jaccard overlap of word triples with a group representative. Review every answer, especially code where symbols can change meaning. Grade one answer first, open the group and apply only the scores and general feedback to up to 100 answers. The server validates the batch in one transaction. This workflow never executes student code.
- **Review library** saves four criterion labels and reusable comments as a JSON set. Share that file with other graders. The numerical scale is 1–4 and weights default to equal shares. Media and paragraph notes stay in individual review files.
- **Exports** include activity CSV and a ZIP with extracted texts, per-paper summaries, released review JSON and grade PDFs. The built-in PDF font has limited character support. Keep JSON for full Unicode and media. Review extracted values before importing CSV into a spreadsheet.

## Private reporting and integration

Run these only as the database owner. Redirect outside the public website and repository. The HTML dashboard has department counts, search, per-assignment summaries, writing profiles and review cues. The dashboard uses client-reported similarity and flags. It contains private identifiers and no original paper text. Local pilot IDs can repeat between rooms. Limit access and delete exports after use.

```sh
python -m classroom.server analytics > ../private-activity.csv
python -m classroom.dashboard > ../private-dashboard.html
```

Optional registration keys are `require_mfa` (true requires a signed amr array containing mfa) and `instructor_domains` (lowercase domains requiring verified instructor email). Configure these only if the identity provider supplies the required claims. The LMS handles sign-in and enrollment. A signed custom `clarity_group` string can provide one filter group per learner. Groups are hidden before blind release. No vendor-specific group API is queried.

Set CLARITY_COACH=1 on the classroom server only after configuring local Ollama and approving the data flow. Students confirm each request. The server enforces the assigned mode and reading level. Requests send up to 8,000 characters to that server. The setting cannot restrict use of separate tools.

## Limits and validation

This pilot has no native institutional account directory, admin enrollment, Canvas Asset Processor, automatic Blackboard group sync, large licensed content archive, secure exam lockdown, handwriting model, validated modern AI or bypasser detector, or formal VPAT/ACR. Offline practice records tab visibility and uses a device clock. A user can change both. Use only for practice. Keep institutional data out until identity, retention, security, accessibility and relevant classroom workflows have been independently reviewed.

## Private pre-checks, activity and removal requests

Enable temporary checks only with permission to use classroom finals for comparison. An instructor must opt in to both class matching and private pre-checks, with immediate report visibility. Once at least three other finals are available, a learner can send a draft for an in-memory check. Only combined word counts come back. The app writes no paper, receipt, draft text, fingerprint or audit event for that check. Configure infrastructure separately to prevent request body logging. Repeated queries can disclose information about the collection through scores, so use synthetic data in the pilot.

Regular submission still creates a database record. Students can request removal using their current receipt. Only an instructor in the same room can approve or reject. Approval removes that checkpoint and the receipt from the active tables. A locked assignment or graded final cannot be removed here. A replacement supersedes an outstanding request for the old draft. Audit records and request metadata remain, and backups, prior exports, screenshots and SQLite storage remnants are outside this workflow. This is not secure erasure.

Instructors can search the most recent 200 actions or export all matching actions to CSV. The log covers sign-in, changes, submissions, marking, withdrawal decisions and exports. Blind mode masks learner IDs until release. The database owner can still see underlying identities. Logs are operational records with no tamper-proof guarantee.

## Configurable teaching tools

- Set three peer questions before the first submission. Each answer remains attached to its prompt.
- Assign four positive integer weights totaling 100. Scores are calculated as the sum of criterion weight × rating / 4. Independent reviewers must use identical labels and weights. Save and share the rubric JSON before marking.
- Download recorded feedback directly or keep it inside the review JSON. Provide accessible text equivalents.
- The local coach accepts a short follow-up question. It sends the last two exchanges with the current draft, keeps up to five turns on screen and clears conversation when the draft changes. Choose Revision for sentence-level review.
