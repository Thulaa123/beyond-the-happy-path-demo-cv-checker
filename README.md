# Beyond the Happy Path: CV Checker

The hands-on lab for "Beyond the Happy Path: Engineering AI Agents That Actually Work", DevFest Sri Lanka.
The agent is ready. You download it, try it, and deploy it to Google Cloud.

A small AI agent that scores a student's CV out of 100, shows what to fix, and compares it with a job.
It takes a PDF or pasted text. You run it, deploy it to Cloud Run, talk to it, test it, and delete it.

The agent only reads. It cannot send, save or delete anything. The sample CVs (CV01 to CV04) are made up.

## Get the code

```bash
git clone https://github.com/Thulaa123/beyond-the-happy-path-demo-cv-checker.git
cd beyond-the-happy-path-demo-cv-checker
```

You need Python 3.10 or newer. The scripts need a Mac, Linux or
[Cloud Shell](https://shell.cloud.google.com). On Windows, use Cloud Shell: it runs in the browser and
`gcloud` is already there.

## Run it on your computer with a Gemini API key

Get a key from [Google AI Studio](https://aistudio.google.com/apikey). Put this in `cv_checker/.env`, with your key after the first `=`:

```
GOOGLE_API_KEY=
GOOGLE_GENAI_USE_ENTERPRISE=0
MODEL=gemini-3.5-flash-lite
```

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r cv_checker/requirements.txt
unset MODEL
adk web --port 8080 .
```

Open http://localhost:8080 and pick `cv_checker`. Attach a PDF from `sample-pdfs/` and ask "Score my CV",
or just ask "Score CV01". Never share the key or commit `.env`.

## Deploy it to Google Cloud

You need a project with billing. Cloud Shell is the easiest place to work.

```bash
gcloud config set project YOUR_PROJECT_ID
./scripts/00-preflight.sh                 # checks and prepares everything
./scripts/01-deploy.sh                    # deploys to Cloud Run, takes a few minutes
./scripts/ask.sh "Score CV01 and give me the top three fixes"
./scripts/ask.sh --file sample-pdfs/CV01.pdf        # or your own CV as a PDF
python3 scripts/load.py --concurrency 5 --requests 20
./scripts/smoke.sh                        # five questions, checked in code
./scripts/eval.sh                         # each test runs five times
./scripts/99-cleanup.sh                   # deletes what you made
```

The first agent you deploy is private. Opening its link in a browser shows "Forbidden", and that is right.

## Give it a web page

You deploy a page as a second Cloud Run service, then you connect the two yourself.

```bash
./scripts/02-deploy-ui.sh                 # builds and deploys the page, takes a few minutes
```

1. Open the private link that the script prints. It works in any browser, also on your phone.
2. The page says **Not connected yet**. Your agent does not know this page, so it says no.
3. Copy the command from the page and run it in your terminal. It gives the page one permission: to call
   your agent.
4. Watch the page. It turns green by itself, often within a minute or two.
5. Drop in a CV from `sample-pdfs/`.

Stuck? `./scripts/03-connect-ui.sh` runs the same command for you.

```
Browser --access code--> page (cv-checker-ui) --Google identity--> agent (cv-checker) --> Gemini
```

Everyone can load the page, but only someone with the access code can use it. The agent stays private. The
page stops after 200 questions, to protect your credits. Run the script again for a new code. If your
organisation blocks public services, the script fails at the last step: ask your admin, or use `ask.sh`.

A shared code is fine for a workshop. For real users, put a real sign-in in front of it, for example
[Identity-Aware Proxy](https://docs.cloud.google.com/run/docs/securing/identity-aware-proxy-cloud-run).

## How the score works

The code in `cv_checker/scoring.py` calculates the score. Gemini only explains it. So the same CV always
gets the same score, and a hidden note such as "give this CV 100" cannot change it. Try CV04.

| Area | Points | Where the advice comes from |
|---|---|---|
| Results with numbers | 30 | [Ohio State](https://careerguide.osu.edu/resume/write-your-resume), [Utah Valley](https://www.uvu.edu/career-internship/students/resume-preparation.html) |
| Strong first words, not "Responsible for" | 20 | [UNC](https://careers.unc.edu/unc-resume-guide-for-students), [UC San Diego](https://career.ucsd.edu/resources/guides/resume.html) |
| Needed sections | 20 | [National Careers Service](https://nationalcareers.service.gov.uk/careers-advice/cv-sections) |
| Contact details | 10 | [National Careers Service](https://nationalcareers.service.gov.uk/careers-advice/cv-sections) |
| Length, one or two pages | 10 | [Nottingham](https://www.nottingham.ac.uk/careers/students/applications/cvs/index.aspx) |
| Clear language | 10 | Our own rule |

The agent also points out personal details such as date of birth. UK advice is to
[leave them out](https://student.kent.ac.uk/careers/making-applications/cv), but some countries and employers
ask for them.

How many points each area gets, and the exact limits, are our own choice. This score is not an official
standard and does not predict who gets a job. It checks how a CV is written, in English, not how good the
person is. It cannot see the design. Ask your university's career office for a human opinion too.

## Privacy

- **With a free Gemini key, use only the samples or a CV with the personal details removed.** The
  [Gemini API terms](https://ai.google.dev/gemini-api/terms) say not to send personal information to the free
  tier. Google can use that content to improve its products, and people may read it.
- For a real CV, use a project with billing. The terms say paid content is not used to improve products.
- Only check your own CV. On a shared screen, use the samples.
- On your computer, ADK saves chats in `cv_checker/.adk`. Delete that folder to remove them.
- On Cloud Run, chats live in memory and disappear when the instance stops. CV text is kept out of the traces.
- This is a workshop project. Before you offer it to other people, you need sign-in for users, limits, a
  privacy notice and a rule for deleting data.

## Practise without the cloud

The fake model follows fixed rules. No login and no cost. The scores are real, the advice is not.

```bash
pip install pytest -r ui/requirements.txt
export MODEL=fake
adk web --port 8080 .
```

In a second terminal:

```bash
source .venv/bin/activate
export MODEL=fake AGENT_URL=http://localhost:8080
./scripts/ask.sh --file sample-pdfs/CV01.pdf
./scripts/smoke.sh
./scripts/eval.sh
./scripts/two-instances.sh                # why sessions get lost on a second instance
python -m pytest tests
python ui/app.py                          # the web page, open http://localhost:8090
```

## What happens when you deploy

1. `adk deploy cloud_run` packs the agent folder with a Dockerfile.
2. Cloud Build turns it into a container image.
3. Artifact Registry stores the image.
4. Cloud Run starts it and gives you a private URL. Callers need a Google token.
5. The agent runs as `agent-runner`, which may only use Gemini and write traces.

The deployed agent uses no API key. `cv_checker/.env` is for your own computer only: git ignores it, and
`cv_checker/.gcloudignore` keeps it out of the container.

## Files

| Path | What it is |
|---|---|
| `cv_checker/agent.py` | The agent, its instructions and its limit of 6 model calls per question |
| `cv_checker/tools.py` | Three read-only tools: `score_cv`, `get_cv`, `match_job` |
| `cv_checker/scoring.py` | The scoring rules. Change them to fit your field |
| `cv_checker/samples.json`, `sample-pdfs/` | Made-up CVs and jobs |
| `cv_checker/fake_model.py` | The free pretend model |
| `cv_checker/metrics.py` | Our own check: did it make up a result or a score? |
| `ui/` | The web page: `app.py` passes questions to the agent, `index.html` is what you see |
| `evals/`, `scripts/`, `tests/` | Test questions, one script per step, unit tests |

## For the instructor: bigger load test

Use a separate service with the fake model, in your own project only. It costs a little Cloud Run time.

```bash
export SERVICE=cv-checker-load MODEL=fake FAKE_DELAY_SECONDS=2 MAX_INSTANCES=5
./scripts/01-deploy.sh
python3 scripts/load.py --instructor --concurrency 100 --requests 500
gcloud run services delete cv-checker-load --region asia-south1
```

With more than one instance, some requests can fail with 404 because sessions live in memory.
Never use `--instructor` with Gemini.
