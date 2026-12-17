# Classroom pilot

Test with invented documents first. This is a single-server research pilot. It has no institutional retention management, independent security assessment or real LMS certification. The static site and the private source server on port 8765 do not host classrooms.

See [policies, receipts, reports and multiple graders](WORKFLOWS.md) for the expanded workflow. The walkthrough uses default settings.

## Local walkthrough

Use Python 3.12 in a virtual environment at the repository root.

```sh
python -m pip install -r classroom/requirements.txt
python -m classroom.server
python -m uvicorn classroom.server:app --host 127.0.0.1 --port 8787 --no-access-log
```

The second command prints six private four-hour access keys for a new room. Treat keys like passwords. Never post or commit them. Each run creates another room. Open http://127.0.0.1:8787 in separate browser profiles for each role. Tabs within a profile share a session. Sign out invalidates the corresponding key. Do not expose local mode to a network.

1. The instructor publishes instructions. Each student can submit one outline, one draft and one final. Checkpoints are independent. The instructor sees the complete submitted texts, server times and student-reported activity summary. Unsubmitted typing stays in the browser. Summaries can be manipulated.
2. Remove names and identifying details before final submission. Once three or more finals exist, the instructor can close submissions and distribute reviews. A randomized cycle gives each author one reviewer and no self-review. Only final text goes to the assigned peer. Names are hidden in peer views but content and small groups may identify authors. The server retains the mapping.
3. Students refresh, enter a strength, question and proposed revision, then send once. Authors refresh to see returned feedback.
4. Instructors select **Grade final**, tap a paragraph and a reusable comment, or drag a comment. Add optional notes and a short voice recording with permission. Rate each criterion from 1–4. The server computes the percentage from the four equally weighted criteria. Return the grade using the matching student button. Regrading replaces prior feedback. Students refresh and open the returned review.
5. The SQLite file ~/.opentour-clarity/classroom.db holds unencrypted student text, grades and recordings. Use a restricted test account and encrypted storage. Stop the service before backing up or resetting it. Resetting the database removes every room. No submissions are added to other students’ similarity indexes automatically.

## LMS admin setup

This experimental adapter implements an LTI 1.3 resource-link launch and an Assignment and Grade Services score POST for an existing line item. Canvas, Blackboard, Moodle and Brightspace are targets for sandbox testing. No live platform has been validated. This does not import LMS rosters, upload original files into the LMS assignment store or create new gradebook columns.

Use a separate instance and database per registration. Serve behind HTTPS with a trusted reverse proxy preserving the public Host header. Set request size and rate limits, restrict logs, and run a single worker. Open launches in a new top-level window. Embedded frames are intentionally blocked.

Register these routes with the school administrator, using the actual public origin.

| Setting | Path |
| --- | --- |
| OpenID Connect login initiation | /login |
| Redirect and resource target | /launch |
| Public signing keys | /jwks |

Generate a unique RSA private key offline, keep it outside the repository and restrict its permissions. Set CLARITY_ORIGIN to the HTTPS origin without a trailing slash. Set CLARITY_LTI to the absolute path of a private JSON registration file using the school-provided values below.

```json
{
  "issuer":"https://lms.example.edu",
  "client":"client-id",
  "deployment":"deployment-id",
  "auth":"https://lms.example.edu/authorize",
  "jwks":"https://lms.example.edu/platform-keys",
  "token":"https://lms.example.edu/token",
  "audience":"https://lms.example.edu/token",
  "key":"/private/tool.pem",
  "kid":"tool-key-1",
  "grade_hosts":["grades.example.edu"]
}
```

Use only trusted exact HTTPS endpoints. The platform must supply a context, resource link, membership role, and the AGS endpoint claim with lineitem and score scope. Grades are sent on explicit return. A failed score remains pending for manual retry. Check the gradebook before retrying after a timeout. Verify token audience, launch claims, role mapping, grading policy, privacy terms and deletion procedures in the school sandbox before any use with real people.

[Launch specification](https://www.imsglobal.org/spec/lti/v1p3) · [Assignment and Grade Services](https://www.imsglobal.org/spec/lti-ags/v2p0)

## Optional grade sync worker

The command below lists counts for a single room with an existing gradebook line. Replace ROOM_ID with the assignment identifier from the database owner’s private dashboard. Configure the same LTI registration as the server. Without --apply, the worker sends nothing.

~~~sh
python -m classroom.sync --room ROOM_ID
~~~

After sandbox verification and institutional authorization, the administrator can schedule the command with --apply using a system scheduler. It sends up to 20 pending, released grades by default, including batch marks. The --limit range is 1–100. Run one worker at a time. Each request holds a database write lock. Failures stay pending and produce a nonzero exit. If a network interruption occurs after remote acceptance, the next run may resubmit the score. Verify the platform’s behavior in a sandbox before enabling retries. The worker records outcomes in the room activity log. No schedule is installed by the app.
