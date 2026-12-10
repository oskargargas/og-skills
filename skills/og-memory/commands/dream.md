# Dream

The goal is fewer, shorter memories: each one is promoted into a permanent doc, moved, merged, compressed, archived or kept, and the index ends within its caps. Nothing is deleted: every memory that leaves the store is packed into the **archive**, and the archive is checked for a **recurrence** before a memory is archived or compressed, so a rare fact retired by mistake is caught when it comes back. Terms (memory, index, trigger, use, permanent doc, archive) are defined in [the reference](../references/memory.md).

Arguments:

- `dry-run`: stop after step 3 and return the plan in the conversation, without changing files or branches.
- A cutoff (a date or a number of days): replaces the default of 14 days.

## 1. Open the pass

1. Read today's date from the clock. For an applied pass in a Git repository, use `chore/memory-dream-YYYY-MM-DD` unless the human chose a branch or an existing working branch should be retained. Without Git, work in the named project directory. A dry run changes no branch.
2. For an applied pass, create the run record `<paths.runs>/YYYY-MM-DD-memory-dream.md` in the project's run-record format, with the human's prompt as its Goal and secrets redacted. For a dry run, keep this information in the conversation.
3. **In scope** are the memories whose file-name date is more than 14 days before today, or before the human's cutoff. Newer memories change only as merge targets. The archive is never in scope.
4. Resolve the archive folder from `paths.memoryArchive`, or `.ai/memory-archive` when the key is unset. For an applied pass, create it when missing.
5. Unpack every `.tgz` in the archive folder into one temporary folder outside the project (`mktemp -d`), each into a subfolder named after its archive. This copy is what you search in step 3; remove it when the pass ends.
6. Write the index size (`wc -lc <paths.memoryIndex>`), the number of memories in scope and the number of archived memories into the record.

Done when the record, or the dry-run response, names the cutoff, the scope count, the archive count and the index size.

## 2. Count uses

For each memory in scope, count the run records that use it:

Search the configured runs folder, including untracked records, for `Used:` entries whose link resolves to that memory. Count distinct run records, not mentions. Resolve each link relative to its record; custom paths and filenames need not match the default layout. Use a filesystem search when Git is absent.

Note the date of the oldest record with a `Used` line. A memory created before it has no usage history, so its zero says nothing.

Done when every memory in scope has a count, and the record states the date usage history starts.

## 3. Plan one action per memory

Read each memory in scope, the memories that share its area or trigger, and the code or doc it describes. Read a run record or transcript only to check what a memory claims.

First compare it with its closest memory:

- **repeats**: the same rule. Merge.
- **changes**: the newer source says something different. The rule with the later source date wins, whatever order you read them in.
- **ends**: the rule stopped holding. Archive it, or compress it to what still applies.
- **unrelated**: judge it on its own.

Then pick its action:

| Action   | When                                                                                                              |
| -------- | ----------------------------------------------------------------------------------------------------------------- |
| Promote  | Its rule applies to most tasks: used in 3 or more runs across different areas. Into a permanent doc.              |
| Move     | Only one skill or package needs it: used in 3 or more runs, all there. Into that skill's or package's doc.        |
| Merge    | It repeats another memory.                                                                                        |
| Archive  | A permanent doc holds its rule, the code or docs make it obvious, it was about one finished task, or it is wrong. |
| Compress | It stays, and its file holds more than the rule, the reason and how to apply it.                                  |
| Keep     | It stays as it is.                                                                                                |
| Ask      | You cannot tell whether it still holds.                                                                           |

- Use counts point at candidates; the content decides the action.
- Age is a question, not a verdict. A memory unused for 30 days or more, with usage history, is an archive candidate: confirm against the code or docs that it no longer earns its place. When you cannot confirm it either way, plan Ask.
- Before you archive a memory because the code contradicts it, read the code.
- Keep is a full outcome. A pass that keeps everything, each with a reason, has succeeded.

### Check the archive for a recurrence

For every memory planned Archive or Compress, search the unpacked archive for the same fact: its area, the files, commands or errors it names, the key terms of its rule. Read each candidate in full. An archived memory that states the same rule, or the same cause behind a different symptom, is a **recurrence**: the fact was retired once and a later agent needed it again. A memory carrying a `Recurred` line has one already.

A recurrence changes the plan:

- **Archive** stands only when the memory is wrong. Otherwise plan Keep, or Promote or Move when the recurrence and the run-record uses together meet their thresholds; each recurrence counts as one use. When a permanent doc already holds the rule and the fact still recurred, the doc's wording did not reach the agent: plan Ask, naming the doc.
- **Compress** keeps every detail the archived copy shows was needed again.
- Add to the live memory one line per archived match, naming it as plain text: `- Recurred: <archived title> (<archive>.tgz:<file>, archived YYYY-MM-DD)`.

Rare is not stale: a fact that comes back months apart is a reason to keep it, however low its use count.

Write the plan into the record, or the conversation for a dry run, as tables in the action-group order defined under [Report](#7-report): memory, use count, recurrences, action, target (for promote, move and merge), reason in a few words.

Done when every memory in scope has exactly one action and a reason, and every planned Archive and Compress names the archive matches found or `none`. With `dry-run`, report the plan to the human and stop.

## 4. Apply the plan

- **Promote** and **Move**: write the rule into the target doc in that doc's own style, in the section where a reader of that doc would look for it. Then archive the memory.
- **Merge**: into the oldest file. Fold the others' Sources and `Recurred` lines into it, then archive the others.
- **Compress**: keep the title sentence, `Area`, `Source`, and a body holding the rule, why it holds and how to apply it, in as few lines as carry them. Drop superseded dated lines and the story of how it was found; retain provenance needed by the project, especially when no version history exists. Keep the rule's meaning exact.
- **Archive**: one archive per pass, `<paths.memoryArchive>/YYYY-MM-DD-memory-dream.tgz` (append `-2` when that name exists):

  1. Copy each memory leaving the store into a temporary staging folder outside the project, and add below its title: `- Archived: YYYY-MM-DD, <action>: <reason>; rule now in <path>` (omit `rule now in` when nothing holds it).
  2. Pack it: `tar -czf <archive>.tgz -C <staging> .`
  3. Verify: `tar -tzf <archive>.tgz` lists every staged file. Only then remove the live files and their index lines.

  Existing archives stay as they are: dream never deletes, rewrites or repacks them.

- **Links**: memories are cited from run records, specs, ADRs, docs and code comments. For every memory you promoted, moved, merged or archived, search project files, including untracked files, for links to that memory and point each link at the doc or memory that holds the rule now. Where nothing holds it, replace the link with plain text naming the memory and `<archive>.tgz:<file>`. Leave `<commit>:` paths as they are.
- **Index**: rewrite the lines of the memories you changed, newest first. While the index exceeds 200 lines or 25 000 bytes, shorten triggers to the task or area alone. If useful entries still exceed the caps, record the remaining excess under Open ends and ask for a consolidation decision; preserve useful memories rather than archiving them to meet a size limit.

Done when every planned action except Ask is applied, every memory that left the store is listed in this pass's archive, and the project-file search finds no link to a moved file.

## 5. Ask

Put every Ask in one message to the human: the memory, what you checked, what is unclear. Apply each answer as the action it implies. Record unanswered ones under Open ends.

Done when every Ask has an answer or sits under Open ends.

## 6. Verify

1. Resolve local Markdown links in the index and links to changed memories from project documents relative to each containing file. Check that their targets exist, including links across custom folder layouts. Record broken links present before the pass under Open ends.

2. `wc -lc <paths.memoryIndex>` is within 200 lines and 25 000 bytes.
3. This pass's archive lists exactly the memories that left the store, no other file in the archive folder changed, and the temporary unpacked and staging folders are removed.
4. Run the repository's fast check when one exists; otherwise inspect changed Markdown and verify links.

Done when the checks pass or each unresolved check is reported under Open ends. Report a partial result if the index still exceeds its caps.

## 7. Report

In the record, under What changed: the count per action, each promoted, moved, merged, compressed and archived memory with its reason, each recurrence found and what it changed, and the index size before and after. Set its Status.

Present the plan and the human-facing summary in these groups, in order:

1. **Upgraded to project instructions**: Promote and Move. For each, show the proposed instruction, its destination file and section, and why it belongs there. In an applied pass, show the instruction actually added. If none qualify, say so explicitly.
2. **Keep**: memories retained as they are, with a short reason.
3. **Compress**: memories shortened, with the rule that remains.
4. **Merge**: duplicates combined, with their destination memory.
5. **Unresolved**: Ask entries, with what remains uncertain.
6. **Archive**: memories moved to the archive, with the reason and the existing rule location when applicable.

Under the group of each memory whose plan a recurrence changed, name the archived match and the action it replaced.

Give each group's count; empty groups other than upgrades may be omitted. Distinguish proposed actions in a dry run from applied changes. A useful promotion candidate that lacks the required usage evidence may be mentioned in the first group as a recommendation, clearly separate from selected Promote/Move actions. Preserve its selected action in the plan.

Leave the changes uncommitted for the human to review in the diff, unless they asked for a commit or a pull request. Reply with the counts, the recurrences found, the index size before and after, and the open Asks.
