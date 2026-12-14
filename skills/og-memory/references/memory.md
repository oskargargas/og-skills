# Memory and run records

Every agent follows this mechanism through the project's `og-memory` block in `AGENTS.md`. Skills that write memory or run records, such as `og-orchestrate`, follow it and add only their own timing. A project's own format docs extend it, and win where they are explicit.

## The store

Paths come from `paths` in `.ai/agentic.config.json`, written by `/og-memory setup`:

| Key                   | Holds                               | Default              |
| --------------------- | ----------------------------------- | -------------------- |
| `paths.runs`          | run records, one per run            | `.ai/runs`           |
| `paths.memory`        | the memories, one file each         | `.ai/memories`       |
| `paths.memoryIndex`   | the index agents read before tasks  | `.ai/MEMORY.md`      |
| `paths.memoryArchive` | `.tgz` archives of retired memories | `.ai/memory-archive` |

Paths may be relative to the project root or absolute. Render links relative to the document containing each link. The relative paths in the examples below illustrate the default layout; adapt them to configured paths. No framework, tracker, package manager or other skill is required.

## Run records

A **run record** is the episodic store and the handoff: one file per run or session that changes the repository, named `YYYY-MM-DD-<slug>.md`. Without a project format, it has a header (started, human, agent, branch, Status) and these sections:

- **Goal**: the first prompt, quoted verbatim with secrets redacted.
- **Progress**: the steps and gates as checkboxes, each finished step with its commit SHA once a later commit can record it. Another session resumes from the first unchecked one.
- **Log**: `HH:MM Human:` with each later prompt quoted verbatim with secrets redacted, and `HH:MM Agent:` with what was done, times read from the clock.
- **Decisions**, **What changed**, **Verification**, **Open ends**.
- **Memories**: each memory this work added, changed or removed, and its uses.

Create it once you start changing files. Update Progress and Log after every prompt and finished task. A pipeline skill's plan or run folder that carries these sections is the record.

Commit a run record only together with the work it records. This holds for every commit, whether you make it or a skill does, such as a review that autofixes or a step that stages everything:

- Stage the run record in every commit of the change it describes.
- Make no commit whose changes are all in run records, and push no such commit that already exists. Propose it to the human, and wait for their answer. Check each commit you would make or push, not the working tree: an unstaged record change never holds back a commit or push of other work.
- A commit cannot hold its own SHA. Name the step in Progress, and write the SHA in with the next commit that carries other changes.
- A pipeline skill that owns its branch commits its run folder with each step's code, as its contract says.

## Memories

A **memory** is one fact a future agent needs and cannot get from the code, the git history or the docs: a bug's cause, a gotcha, an unwritten convention, a better way to do a recurring task. Its file in `paths.memory` is named `YYYY-MM-DD-<slug>.md`, dated when it was created. Without a project format:

```markdown
# <The memory as one sentence>

- Area: <part of the product or codebase>
- Source: <bug, PR, run record or conversation it came from>

<The rule, why it holds, and how to apply it.>
```

Date each claim and cite its source: a PR, a commit with its repository, a run record. A changed claim gets a new dated line, and the old one is marked `(superseded YYYY-MM-DD)`. Keep memories true: update the memory that covers a fact before adding a near-duplicate.

The **index** holds one line per memory, newest first, within 200 lines and 25 000 bytes:

```markdown
- [Title](memories/YYYY-MM-DD-slug.md): when it applies
```

The text after the colon is the **trigger**: the task or area where an agent should open the memory.

The **archive** in `paths.memoryArchive` holds every memory `/og-memory dream` retired, packed as one `.tgz` per pass, each memory unchanged except for an `Archived:` line. Packing keeps retired memories out of agents' reads and searches. Only dream unpacks it, to recognise a retired fact that comes back as a recurrence instead of retiring it again. Nothing is deleted from it.

## Query, use, record

- **Query**: before a task or a decision, read the index and open each memory whose trigger matches.
- **Use**: when a memory changes what you do, add a line to the run record's Memories section. Opening a memory is not a use.

  ```markdown
  - Used: [Title](../memories/YYYY-MM-DD-slug.md): what it changed
  ```

- **Record**: after a human corrects you, after you fix a bug, or when you learn anything a future agent needs, write the memory, its index line, and an `Added:` or `Changed:` line in the run record's Memories section.

## Permanent docs

A **permanent doc** is where a rule lives once it stops being a memory: agent instructions (`AGENTS.md`, `CLAUDE.md`, a package's own), the standards they point to (coding, testing, review), an ADR or other doc under `docs/`, or a skill's file or its project override in `.ai/skills/<skill>/SKILL.md`. `/og-memory dream` promotes memories into them and archives the originals.

## Consolidation

Only a human starts `/og-memory dream`. Suggest it when the index nears its caps or contradicts itself; never schedule it.
