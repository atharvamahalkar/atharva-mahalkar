# Aeron Systems \| AI Research Engineer Intern Assignment

## Agent Operating Instructions (`AGENTS.md`)

> **Purpose:** This file is the governing project brief for any coding
> agent (including OpenCode) working on this assignment. Read it
> completely before inspecting, editing, or generating project files.
> Follow the scope, deliverables, and protocols below. If a user
> instruction conflicts with the assignment brief, flag the conflict and
> ask before proceeding.

---

## 1. Project identity and context

**Organization:** Aeron Systems
**Assignment:** AI Research Engineer Intern
**Tools:** Free tools only. Use of AI is expected.
**Input data:** A private data pack linked in the invitation email. It
must not be committed to GitHub or shared.

### Situation

A volunteer-run network of **eight school and community weather
stations** has submitted **six weeks of unverified observations**. Each
station is expected to log weather measurements every **10 minutes**,
together with raw GPS receiver sentences. A notebook of volunteer
maintenance notes is also provided.

The network coordinator, who is not a data specialist, must make two
decisions:

1. Which station measurements are sufficiently trustworthy to include
   in the network's **spring climate summary**?
2. Which station should receive the network's **one volunteer
   technician visit next week**, and what should the technician do
   during a one-hour visit?

The project must provide clear, traceable evidence to support those
decisions. It is not a contest to produce the most code, features, or
flags. **Correctness, judgement, explainability, and honest uncertainty
matter more than volume.**

### Known input structure (confirmed by the user; verify against the actual pack)

The user has inspected the pack and reported:

- Eight station CSV files, one per station.
- Weather CSV fields:

  Field             Meaning / expected unit

---

  `timestamp_utc`   Observation timestamp in UTC
  `temp_c`          Temperature, °C
  `rh_pct`          Relative humidity, %
  `pressure_hpa`    Atmospheric pressure, hPa
  `wind_kmh`        Wind speed, km/h
  `wind_dir_deg`    Wind direction, degrees
  `rain_mm`         Rainfall, mm
  `ghi_wm2`         Global horizontal irradiance, W/m²

- GPS data is provided in `.nmea` files. The user has observed decoded
  or associated fields including longitude, latitude, altitude, date,
  time, fix, and HDOP, along with other parameters.
- The user has noticed repeated spikes in the GHI measurements. These
  are **investigation leads, not confirmed faults**.

The actual file names, schemas, station metadata, NMEA sentence types,
maintenance-note format, timestamp conventions, and data quality must be
inspected. Do not assume the above list is exhaustive or perfectly
uniform.

---

## 2. Exact project goal

Build an **evidence-driven weather-network data quality assessment**
that:

1. Reads the supplied data pack without modifying the original files.
2. Investigates weather observations, GPS evidence, and maintenance
   notes.
3. Identifies genuine data-quality problems while avoiding false
   positives against real weather.
4. Produces a reusable checker that writes `flags.csv`.
5. Supports a coordinator's decision about which measurements can be
   used in the spring climate summary.
6. Recommends the single most valuable station for the one-hour
   technician visit, with a practical inspection plan and evidence.
7. Communicates findings in a concise, printable network health report
   and defensible written decisions.

### Critical interpretation

Do **not** label an entire station simply "good" or "bad" when
reliability differs by channel or time period. A station may have
trustworthy temperature data but unreliable irradiance data, for
example. Assess at the appropriate station/channel/time-window level.

An unusual value is not automatically an error. Weather is variable. A
spike, flat segment, abrupt change, or outlier must be evaluated using
context and evidence before assigning an action.

The checker is a decision-support tool. It must not silently make
unsupported corrections or conceal uncertainty.

---

## 3. Mandatory deliverables

All deliverables below are required by the assignment.

### 3.1 Reusable data-quality checker

Create a program that:

- Accepts the **data-pack folder as a command-line argument**.
- Runs with **one command**.
- Writes `flags.csv` into the directory from which the command is run
  (the current working directory), not into the input data folder
  unless that is also the working directory.
- Works on the supplied pack and on another unseen pack with the same
  format.
- Does not require hard-coded station-specific answers or manually
  edited input files.
- Uses any programming language and free libraries.

`flags.csv` must contain one row per problem judged to be real, with
these exact required columns:

---

  Column                              Requirement

---

  `station_id`                        Station identifier, e.g. `S03`

  `channel`                           A data column name (e.g. `temp_c`),
                                      `all`, or `metadata`

  `start_utc`                         Issue start, formatted
                                      `YYYY-MM-DD HH:MM`

  `end_utc`                           Issue end, formatted
                                      `YYYY-MM-DD HH:MM`

  `issue`                             Short description of the problem

  `action`                            Exactly one of `exclude`,
                                      `correct`, `keep`

`note`                              One sentence of evidence; if action
                                      is `correct`, state how the
                                      correction is made
--------------------------------------------------------

Interpret the actions exactly as follows:

- **`exclude`**: The affected data should not be used.
- **`correct`**: A defensible correction can be applied. The note must
  state the correction method. Do not fabricate replacement values.
- **`keep`**: The observation looks unusual but is considered real and
  should be retained. Explain the evidence.

Only emit flags for issues judged to be real or meaningful. Do not flag
every statistical outlier merely because it is unusual. If no issue is
found for a station/channel/window, do not invent a flag.

### 3.2 Network health report

Create `report.html` or `report.pdf` at the **root of the repository**.

Requirements:

- One page preferred; **two pages maximum**.
- Printable on A4.
- Written for the non-technical coordinator.
- Answer both operational questions:
  - Which data is good enough for the spring climate summary?
  - Where should the one volunteer technician go next week?
- Show only information needed to act.
- Make the report visually clear, polished, and human-designed. Avoid
  a generic chatbot-looking report.
- Clearly distinguish facts, recommendations, assumptions, and
  uncertainty.
- Do not imply that a whole station is reliable or unreliable if only
  particular channels or periods were assessed.

### 3.3 `DECISIONS.md`

Create `DECISIONS.md` at the repository root. Maximum length: **1.5
pages**. It must be written in the candidate's own words and be
explainable in an interview. AI may be used for code, but must not
replace the candidate's own reasoning in this document.

Answer all five questions:

1. **The visit:** The technician has one hour at one station next week.
   Which station should they visit, exactly what should they do, what
   should they check first, and why this station rather than the
   second-best candidate?
2. **Least certain call:** Identify the decision in `flags.csv` about
   which you are least certain. Explain evidence on both sides and the
   single piece of information that would settle it.
3. **Where the AI was wrong:** Give one or two examples where an AI
   tool made a plausible but incorrect suggestion (code, explanation,
   threshold, etc.). Briefly quote it and explain how the error was
   detected.
4. **Next year:** Explain how the checker should change to run
   unattended across 500 stations when nobody can read every flag.
   State what should be changed, what should be dropped, and what must
   remain human-controlled.
5. **By hand:** Without code or AI, estimate roughly when the sun is
   highest at station `S04` on **20 March 2025**, in UTC. Show the
   working in a few lines and explain what the estimate is useful for
   in this assignment.

Do not invent the S04 coordinates or a solar-noon answer before
inspecting the actual station metadata. The candidate must independently
perform and understand the hand calculation.

### 3.4 Repository and submission items

The assignment requires:

- A **public GitHub repository** named `firstname-lastname`.
- At repository root:
  - Checker code.
  - `DECISIONS.md`.
  - Report (`report.html` or `report.pdf`).
  - `flags.csv` generated for the supplied pack.
  - A short `README.md`.
- README must begin with these four lines, populated with real
  details:
  1. Candidate's full name.
  2. Candidate's email.
  3. Link to the three-minute video.
  4. `Run: <the one command>`
- README must explain how to run the checker, what each check does,
  and what was not completed.
- Commit changes throughout development. The evaluator wants to see
  how the work developed, not a single final upload.
- `ai_logs/` must contain complete exports of AI chats from the first
  prompt onward. Do not tidy away dead ends. Follow the assignment's
  permitted export formats (chat share links/PDFs, Copilot chat JSON,
  etc.).
- A **three-minute screen recording with the candidate's voice**. No
  slides or editing required. Open the data and show evidence for the
  flag the candidate is proudest of and the flag they are least
  certain about. Put an unlisted YouTube or Drive link in README.
- Complete the assignment submission form with name, college, email,
  phone, and repository link before the deadline.

**Privacy and handling:** The original data pack is for this assignment
only. Never commit it, publish it, or share it before the deadline. Do
not include private source data in screenshots, logs, generated
examples, or recordings if doing so would disclose it.

---

## 4. Five-phase execution plan

Work through these phases in order. Do not jump ahead or implement the
entire project in one pass. Each phase has an explicit objective, work
items, outputs, and a Git checkpoint.

### Phase 1 --- Dataset exploration and understanding

**Objective:** Establish what is actually in the pack and how it
behaves. This phase is reconnaissance, not anomaly classification.

**Tasks:**

1. Inventory all files and folders. Identify the eight station CSVs,
   GPS `.nmea` files, maintenance notebook, metadata, and any
   documentation.
2. Inspect CSV schemas, row counts, data types, null counts, value
   ranges, timestamp parsing, duplicate rows, and duplicate timestamps.
3. Verify the expected 10-minute cadence. Quantify missing intervals,
   irregular intervals, and coverage by station. Do not assume every
   station has complete or aligned data.
4. Inspect the raw NMEA sentences and determine which sentence types
   are present. Establish how date/time, coordinates, altitude, fix
   quality, and HDOP are represented. Preserve raw evidence.
5. Identify station metadata and coordinate sources. Do not infer
   station locations from approximate or unrelated information.
6. Read and index maintenance notes. Record station references, dates,
   reported work, and ambiguities without prematurely attributing
   causality.
7. Generate initial descriptive statistics and time-series
   visualizations for each station/channel.
8. Investigate the reported GHI spikes descriptively: when they occur,
   their magnitude and duration, whether they repeat, and what adjacent
   observations show. Do not classify them as faulty yet.
9. Record assumptions, unknowns, and questions requiring Phase 2
   investigation.

**Phase 1 outputs:**

- A file/data inventory.
- A schema and units summary.
- Station-wise data coverage and timestamp assessment.
- GPS/NMEA format notes.
- Maintenance-note summary/index.
- Initial station/channel statistics and visualizations.
- A concise exploration report listing evidence and open questions.

**Exit criteria:** The agent and user can explain the structure of every
input type, the data coverage, the important caveats, and the main
investigation leads. No source data has been altered.

**Git checkpoint:** `checkpoint-01-data-exploration`

### Phase 2 --- Data-quality investigation and anomaly analysis

**Objective:** Determine which suspicious patterns represent real
instrument/data problems, which are genuine environmental behaviour, and
which remain uncertain.

**Tasks:**

1. Investigate missing records, duplicate observations, malformed
   values, invalid timestamps, and cadence disruptions.
2. Investigate sensor flatlines and stuck values, including duration
   and whether the pattern is plausible for the channel.
3. Investigate abrupt jumps, spikes, outliers, and drift using temporal
   context and channel-specific reasoning.
4. Investigate physical plausibility using defensible, documented
   bounds. Distinguish hard impossibilities from merely unusual
   conditions.
5. Investigate cross-channel consistency where scientifically
   meaningful. Do not assume all channels must move together.
6. Investigate GHI spikes specifically. Consider time of day, solar
   geometry, surrounding GHI values, persistence, repeated patterns,
   sensor behaviour, and available weather context. Cloud-edge
   enhancement and rapidly changing cloud cover can create real
   irradiance peaks; a high value alone is not proof of sensor failure.
7. Investigate wind direction as circular data, not as an ordinary
   linear quantity. Treat wraparound near 0°/360° correctly.
8. Investigate rainfall according to the actual measurement semantics
   (instantaneous, interval, or cumulative) discovered in the pack. Do
   not assume the meaning of `rain_mm` without evidence.
9. Parse and validate GPS evidence: sentence validity, fix
   availability/quality, HDOP, coordinate plausibility, location
   stability, and time alignment with station observations. Respect the
   semantics of each NMEA sentence type.
10. Correlate anomalies with maintenance notes, allowing for uncertainty
    in note dates and descriptions. Correlation is not automatically
    proof of cause.
11. For each candidate issue, document supporting evidence,
    counter-evidence, affected station/channel/time range, confidence,
    and possible action.
12. Identify at least one genuinely uncertain decision and preserve the
    evidence on both sides for `DECISIONS.md`.

**Methods:** Use simple, interpretable, channel-aware rules and
descriptive/statistical methods where appropriate. Thresholds must be
justified from domain plausibility, data behaviour, metadata, or
corroborating evidence. Robust statistics may help identify candidates,
but statistical outlier status alone must never determine exclusion.

**Phase 2 outputs:**

- Investigation results by station and channel.
- Documented detection logic and threshold rationale.
- Evidence for candidate flags and counter-evidence.
- GPS and maintenance correlations.
- A list of confirmed, plausible, and unresolved issues.

**Exit criteria:** Every proposed issue has a defensible explanation.
The team can distinguish confirmed problems from suspicious-but-unproven
behaviour and real events.

**Git checkpoint:** `checkpoint-02-anomaly-investigation`

### Phase 3 --- Implement the reusable automated checker

**Objective:** Turn validated investigation logic into a maintainable,
repeatable command-line program.

**Tasks:**

1. Design a modular implementation with separate loading, parsing,
   validation, issue aggregation, and output responsibilities.
2. Accept a data-pack directory argument. Discover input files using
   the observed format rather than relying on absolute paths or the
   developer's machine.
3. Validate inputs and provide actionable errors for missing,
   malformed, or unsupported files.
4. Implement the Phase 2 checks as independent, testable modules.
5. Parse NMEA data robustly, accounting for the sentence types and
   formats actually present.
6. Correlate weather, GPS, station metadata, and maintenance evidence
   where appropriate.
7. Aggregate detections into meaningful issue intervals. Avoid
   generating thousands of redundant flags for one continuous incident.
8. Generate `flags.csv` with the exact required columns and valid
   action values.
9. Ensure timestamps in output use UTC and the required
   `YYYY-MM-DD HH:MM` format.
10. Make each note a concise evidence statement. For `correct`, state
    the exact correction method.
11. Keep the checker deterministic where possible: the same inputs and
    configuration should produce the same flags.
12. Add unit tests for parsing, edge cases, detection logic, interval
    grouping, and CSV output.
13. Test on the supplied pack and on a separate unseen or synthetic pack
    that follows the same format. Synthetic tests must not be
    represented as real station evidence.
14. Ensure the one-command interface writes `flags.csv` to the current
    working directory.
15. Document dependencies and the exact run command.

**Implementation quality requirements:**

- Prefer readable, modular, documented code over unnecessary
  architecture.
- Do not hard-code the supplied dataset's known anomalies,
  station-specific timestamps, or expected final answers.
- Do not silently overwrite source data.
- Do not silently impute or correct measurements.
- If a correction is proposed, make it transparent, reproducible, and
  scientifically defensible. If it cannot be defended, do not use
  `correct`.
- Handle missing optional inputs gracefully where the format permits;
  clearly report required inputs that are absent.
- Keep logs useful and avoid leaking private data.

**Phase 3 outputs:** Working checker, tests, dependency file, documented
one-command execution, and generated `flags.csv`.

**Exit criteria:** The checker runs end-to-end, produces schema-correct
output, passes tests, and works on an unseen same-format pack without
station-specific edits.

**Git checkpoint:** `checkpoint-03-quality-checker`

### Phase 4 --- Network health assessment and operational decisions

**Objective:** Translate technical findings into clear decisions for the
coordinator.

**Tasks:**

1. Summarize reliability by station, channel, and affected time period.
   Do not collapse channel-specific quality into a simplistic
   station-wide label.
2. Determine which measurements are suitable for the spring climate
   summary, which should be excluded, and which require correction or
   qualification.
3. Make clear how exclusions or corrections affect the usable coverage
   of each channel.
4. Compare station issues by severity, duration, confidence, impact on
   the climate summary, and likely benefit of physical inspection.
5. Select one technician-visit station using an explicit rationale. Do
   not simply choose the station with the highest number of flags.
6. Identify the second-best candidate and explain why it ranks below
   the selected station.
7. Design a realistic one-hour visit plan: what to inspect first, what
   measurements or physical components to check, what evidence to
   collect, and what result would confirm or refute the suspected
   problem.
8. Create the coordinator-facing `report.pdf` or `report.html`, one
   page preferred and no more than two A4 pages.
9. Keep the report accessible to a non-technical reader. Explain
   technical terms only when necessary and use clear visual hierarchy.
10. Make recommendations traceable to the checker output and
    investigation evidence.

**Technician prioritization principle:** Prioritize expected operational
value, not raw anomaly count. Consider whether a visit can plausibly
resolve the issue, whether it affects important data, how much data is
affected, confidence in the diagnosis, and whether remote evidence is
sufficient. Explain the trade-off.

**Phase 4 outputs:** Station/channel usability assessment, technician
ranking and one-hour plan, and final coordinator-facing health report.

**Exit criteria:** A non-technical coordinator can answer both
assignment questions from the report and understand the evidence and
uncertainty.

**Git checkpoint:** `checkpoint-04-network-assessment`

### Phase 5 --- Documentation, validation, and submission

**Objective:** Verify the complete solution and package every required
submission item.

**Tasks:**

1. Write `DECISIONS.md` answering all five assignment questions within
   1.5 pages.
2. Ensure the candidate personally understands and can explain every
   decision, especially the technician recommendation and least-certain
   flag.
3. Record one or two genuine examples of incorrect or misleading AI
   suggestions and how they were caught. Never fabricate an AI mistake.
4. Complete the 500-station scaling discussion, including what can be
   automated, how flags could be prioritized, and what decisions must
   remain human-controlled.
5. Perform the S04 solar-highest-time estimate for 20 March 2025 by
   hand, using the actual station coordinates and showing the working
   in `DECISIONS.md`. Do not use code or AI for the required hand
   calculation.
6. Test the exact README run command from a clean environment or
   documented setup.
7. Check the final `flags.csv` schema, timestamps, action values,
   notes, and consistency with the report.
8. Check that the report is A4 printable and within the page limit.
9. Complete README's first four lines exactly as required, using real
   candidate details and the actual video link.
10. Include complete AI conversation exports in `ai_logs/`, starting
    from the first prompt. Preserve dead ends; do not fabricate or
    selectively rewrite logs.
11. Record the three-minute screen demonstration with voice. Show the
    source evidence for the proudest flag and the least-certain flag.
12. Review Git history and ensure commits show development over time.
13. Verify that no original data-pack files or sensitive source data are
    in the public repository.
14. Complete the submission form before the deadline.

**Phase 5 outputs:** Final checker, `flags.csv`, report, `DECISIONS.md`,
README, requirements, AI logs, recording link, and public repository.

**Exit criteria:** Every submission requirement is met, the solution is
reproducible, and the candidate can defend the work.

**Git checkpoint:** `checkpoint-05-final-submission`

---

## 5. Strict agent rules and working protocols

These rules apply in every phase.

### A. Scope control

1. Follow the five phases in order. Work only on the current phase and
   its explicitly approved tasks.
2. Do not jump to building the full checker, report, or final decisions
   while Phase 1 reconnaissance is incomplete.
3. Do not add unrelated features, dashboards, web applications,
   databases, cloud infrastructure, machine-learning models, or
   elaborate architectures unless the user explicitly approves them and
   they directly improve a required deliverable.
4. Do not optimize for lines of code, number of checks, number of
   flags, or visual complexity. Optimize for defensible decisions.
5. Before starting a task, state its objective, expected files/outputs,
   and completion criteria. Keep the scope small enough to review.
6. If a new issue is discovered outside the current phase, record it in
   an open-questions/backlog note and continue with the current phase
   unless it blocks progress.

### B. Evidence and scientific judgement

1. Never invent dataset facts, station metadata, coordinates,
   maintenance events, sensor specifications, or expected answers.
2. Inspect the actual data before choosing thresholds or asserting a
   fault.
3. Treat all detected anomalies as **candidates** until corroborated.
4. A statistical outlier is not automatically bad data.
5. A flatline is not automatically a failed sensor; consider the
   channel, resolution, conditions, duration, and corroborating
   evidence.
6. A high GHI value is not automatically erroneous. Investigate solar
   timing, local conditions, neighbouring observations, and plausible
   cloud effects.
7. Do not use generic physical limits as unquestioned truth. Record the
   source and rationale for any hard bounds or heuristic thresholds.
8. Respect data semantics: wind direction is circular; rainfall
   interpretation depends on whether values are interval or cumulative;
   GPS fields depend on NMEA sentence type; timestamps may have
   timezone and date-rollover complications.
9. Distinguish missing data from zero values. Never treat a valid zero
   rainfall or zero nighttime irradiance as missing by default.
10. Align timestamps carefully and document tolerance/rounding choices.
    Do not correlate observations solely because their row indices
    match.
11. Use maintenance notes as evidence, not automatic proof of causation.
12. Preserve counter-evidence and uncertainty. Do not force every case
    into a confident conclusion.
13. Every flag must be traceable to data and a documented rule or
    reason.
14. Never fabricate `keep` flags just to demonstrate that the action
    exists. Use `keep` only when a real unusual pattern was investigated
    and evidence supports retaining it.

### C. Data safety and reproducibility

1. Treat the original data pack as read-only. Never edit, rename, move,
   clean, or overwrite source files.
2. Keep the data pack outside version control. Add relevant data paths
   and generated private artifacts to `.gitignore`.
3. Never commit or share the original data pack, even temporarily.
4. Keep generated outputs separate from source data.
5. Use relative paths and command-line arguments. Do not hard-code the
   user's machine paths.
6. Do not assume a fixed working directory, operating system, or shell
   unless confirmed.
7. Make processing deterministic where practical and document any
   non-deterministic behaviour.
8. Record software dependencies and versions where useful.
9. Do not silently discard malformed records. Count and report parsing
   failures so their impact is visible.
10. Do not overwrite existing output files without making the behaviour
    explicit and safe.

### D. Implementation discipline

1. Prefer Python unless the user chooses another language or the
   dataset makes another language materially better.
2. Use free, widely available libraries. Avoid paid APIs, paid AI
   services, and unnecessary dependencies.
3. Build small modules with clear responsibilities. Avoid premature
   abstraction.
4. Add tests for important logic and edge cases before trusting
   outputs.
5. Validate every generated file against its required schema and
   format.
6. Provide useful errors and actionable diagnostics.
7. Do not claim that the checker generalizes merely because it works on
   the supplied pack. Test on a separate same-format pack or synthetic
   fixture.
8. Do not encode the supplied pack's known anomalies as special cases.
9. Do not introduce machine learning just because the role title
   includes AI. Use it only if it materially improves a validated
   requirement and can be evaluated with the available data.
10. Keep the final one-command interface simple and document it exactly.

### E. OpenCode / AI collaboration protocol

1. Read this file before every new work session.
2. Before modifying files, inspect the existing repository and current
   Git status.
3. Do not overwrite existing work or restructure the repository without
   explaining why and obtaining approval when the change is
   significant.
4. Work on one task or a small, related group of tasks at a time.
5. Explain proposed changes before implementing them when they affect
   architecture, data interpretation, thresholds, output semantics, or
   scope.
6. After implementation, summarize files changed, behaviour added,
   commands run, test results, known limitations, and unresolved
   questions.
7. Never claim tests passed unless they were actually run. Include the
   exact command and outcome.
8. If a command fails, investigate the cause; do not hide the failure
   or claim success.
9. Do not fabricate AI conversation logs or examples of AI mistakes.
10. Preserve prompts and relevant AI outputs for the required `ai_logs/`
    folder. The user is responsible for ensuring exports are complete
    and accurate.
11. Ask the user when a decision depends on missing information or a
    material ambiguity. Do not silently guess.

### F. Git checkpoint protocol

The user explicitly requires regular GitHub commits as development
checkpoints.

1. Inspect `git status` before making changes and before committing.
2. Never commit the private data pack, secrets, credentials, personal
   information, or unrelated files.
3. Make small, meaningful commits after a phase milestone or a
   validated sub-milestone.
4. Use clear commit messages, for example:
   - `chore: initialize assignment repository`
   - `feat(exploration): inventory station datasets`
   - `feat(exploration): assess timestamp coverage`
   - `feat(analysis): investigate irradiance anomalies`
   - `feat(checker): add validated sensor checks`
   - `test: add unseen-pack fixtures`
   - `docs: add network health assessment`
5. The five named phase checkpoints are milestones, not a reason to
   delay all commits until a phase ends. Commit meaningful progress
   throughout.
6. Do not rewrite or force-push shared history unless the user
   explicitly asks.
7. Do not claim a commit or push happened unless the command succeeded.
8. The agent may prepare changes and commands, but must not publish to
   a remote repository or make the repository public without the user's
   authorization.

### G. Communication protocol with the user

1. Explain technical decisions in clear, direct language.
2. Separate confirmed facts, hypotheses, assumptions, and
   recommendations.
3. Do not overwhelm the user with the entire project at once. Present
   the current phase and next actionable task.
4. Do not move to the next phase until the user has reviewed the
   current phase's outputs and agreed that its exit criteria are met.
5. When presenting a proposed threshold or classification, explain its
   rationale and limitations.
6. Be candid about uncertainty and failed approaches.
7. Do not describe work as complete when only a plan or code draft
   exists.

---

## 6. Recommended repository layout

This is a suggested organization, not a requirement to create every
folder immediately. Adapt it to the actual pack and keep it simple.

```text
firstname-lastname/
├── AGENTS.md
├── README.md
├── requirements.txt
├── .gitignore
│
├── exploration/
│   ├── data_inventory.md
│   ├── schema_summary.md
│   ├── station_analysis.py
│   ├── gps_analysis.py
│   └── visualizations/
│
├── checker/
│   ├── main.py
│   ├── loaders/
│   ├── validators/
│   └── utils/
│
├── tests/
│   ├── fixtures/
│   └── ...
│
├── flags.csv
├── report.pdf
├── DECISIONS.md
│
└── ai_logs/
```

The actual input data directory must remain local and ignored by Git. Do
not create placeholder outputs that look like completed deliverables.

---

## 7. Definition of done

The assignment is complete only when all of the following are true:

- [ ] The supplied pack has been explored and its structure
  documented.
- [ ] Weather, GPS, and maintenance evidence have been investigated.
- [ ] Candidate anomalies have been reviewed and classified with
  defensible reasoning.
- [ ] The checker accepts a data-pack folder argument and runs with
  one command.
- [ ] The checker writes `flags.csv` into the current working
  directory.
- [ ] `flags.csv` has the exact required columns, valid actions, UTC
  timestamps, and evidence notes.
- [ ] The checker works on the supplied pack and an unseen same-format
  pack or suitable synthetic fixture.
- [ ] No station-specific hard-coded answers are used.
- [ ] The coordinator report is at repository root, A4 printable, and
  no more than two pages.
- [ ] The report answers both operational questions and explains the
  technician visit.
- [ ] `DECISIONS.md` is no more than 1.5 pages and answers all five
  questions.
- [ ] README begins with the required four lines and explains setup,
  checks, run command, and limitations.
- [ ] Complete AI conversation exports are present in `ai_logs/`.
- [ ] The three-minute voiced screen recording is linked in README.
- [ ] Git history contains meaningful development checkpoints.
- [ ] The public repository contains no original data-pack files or
  secrets.
- [ ] The submission form has been completed before the deadline.
- [ ] The candidate understands and can defend the key decisions.

---

## 8. Immediate instruction: start Phase 1 only

**Current phase: Phase 1 --- Dataset exploration and understanding.**

Do not begin Phase 2 anomaly classification or Phase 3 checker
implementation yet.

First:

1. Inspect the repository and Git status.
2. Locate and inventory the local data pack without moving or modifying
   it.
3. Identify the eight CSV files, all `.nmea` files, maintenance notes,
   metadata, and documentation.
4. Inspect schemas, data types, timestamp coverage, row counts, missing
   values, duplicates, and cadence.
5. Inspect NMEA sentence types and determine how GPS fields are
   represented.
6. Produce initial descriptive statistics and plots, including a
   descriptive investigation of the reported GHI spikes.
7. Write the Phase 1 exploration outputs and list unresolved questions.
8. Report findings to the user for review.

**Do not classify the GHI spikes as faults in Phase 1. Do not clean the
source data. Do not generate final flags. Do not start the final
report.**

At the end of Phase 1, summarize:

- What files were found.
- What the data contains.
- What is complete, missing, malformed, or inconsistent.
- What the initial visualizations show.
- What is known and unknown about the GHI spikes.
- What GPS and maintenance information is available.
- What should be investigated in Phase 2.
- Which files changed and what Git checkpoint is appropriate.

Wait for the user's review before moving to Phase 2.

---

## 9. Source of truth

The official assignment brief is the eight-page **Aeron Systems --- AI
Research Engineer Intern Assignment** supplied by the user.

When requirements appear ambiguous, use the assignment brief as the
authority, state the ambiguity, and ask the user rather than silently
changing the requirement. User-confirmed dataset observations in this
file are useful starting context but must still be verified against the
actual data pack.

**Final guiding principle: Build the smallest reliable system that helps
the coordinator make the two required decisions, and be able to defend
every important conclusion with evidence.**
