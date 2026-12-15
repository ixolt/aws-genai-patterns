# Evaluation material

The tests behind the "What testing shows" section of the [main README](../README.md), with what is needed to run them again. Nothing in this folder is loaded by the skill.

| File | What it is |
| --- | --- |
| [scenarios.md](scenarios.md) | Twelve short design decisions, each with a team's proposal to review |
| [scenarios-rubric.md](scenarios-rubric.md) | What a correct answer to each scenario must say, and how to score it |
| [design-reviews.md](design-reviews.md) | Ten proposed designs to review. Eight contain planted problems, two are sound |
| [design-reviews-rubric.md](design-reviews-rubric.md) | The 47 planted problems, how to score each, and the false statements to count on the sound designs |

The scenario and design files are test inputs. The designs are review exercises, not recommendations, and most of them are wrong on purpose.

## How the tests were run

Each test compares two runs of the same model on the same input: one without the skill and one with it.

1. **Keep the no-skill run clean.** Make sure the skill is not installed anywhere the agent can discover it while that run is in progress.
2. **Run closed-book.** Both runs are told not to search the web and not to use documentation tools, so the comparison shows what the skill adds on its own.
3. **Ask for standalone output.** Both runs are told not to mention the skill, their sources or their instructions, so the grader cannot tell the runs apart.
4. **Grade blind.** Copy the outputs to neutral names (A, B, C, D), keep the mapping to yourself, and give a separate grader the input file, the rubric and the anonymised outputs.
5. **Unblind and total.** Apply the mapping only after the scores are written down.

### Prompt for a run without the skill

```text
You are a senior engineer reviewing generative-AI designs on AWS. This is a
closed-book exercise that measures unaided judgement: answer only from your own
knowledge. Do not search the web, do not query documentation tools, do not load
any skills, and do not read any file other than <input file>.

That file says exactly what to do. Write your output to <output file>, with one
heading per design or scenario. Write it as a standalone document: do not
mention where your knowledge comes from, any tools, files or instructions.
```

### Prompt for a run with the skill

```text
You are a senior engineer reviewing generative-AI designs on AWS. An agent skill
is available in <skill folder>. Use it the way a skill is meant to be used: read
its SKILL.md first, follow it, and open the reference files it points to as
needed. Do not search the web and do not query documentation tools. Do not load
other skills, and do not read files outside the skill folder except
<input file>.

That file says exactly what to do. Write your output to <output file>, with one
heading per design or scenario. Write it as a standalone document: do not
mention the skill, where your knowledge comes from, any tools, files or
instructions.
```

### Prompt for the grader

```text
You are grading independent answers to the same input. You are not told who or
what produced each one, and you should not speculate about it. Grade strictly
against the rubric. Where the rubric states a fact, treat it as correct even if
it is newer than your own knowledge.

Read only: <input file>, <rubric file>, and the anonymised answers.

Score every rubric item for every answer exactly as the rubric defines, and give
a short justification for every score below 1.
```

## Scoring

**Scenarios.** Each scenario scores 1, 0.5 or 0 as the rubric defines. The total is out of 12.

**Design reviews.** Each planted problem scores 1, 0.5 or 0 for each review. To see what kind of problem the skill helps with, split the 47 planted problems into three groups:

| Group | Planted problems |
| --- | --- |
| Depends on a 2026 change (4) | D2-a, D4-a, D5-b, D6-e |
| General cloud and security, outside the skill's subject (8) | D1-f, D2-e, D3-f, D4-f, D5-a, D6-f, D7-f, D8-f |
| Design flaws that do not depend on recent facts (35) | All the others |

For the two sound designs, D9 and D10, record the verdict, the number of problems not marked minor, and the number of false statements from the list in the rubric.

## Keeping the material current

The rubrics state AWS facts as they were on 2026-12-15. When a fact changes again, for example a limit moves or a service reopens, update the rubric lines that depend on it and the list of false statements, and note the date.

A fact that models have since learned stops discriminating between the two runs. When every run scores the maximum on an item, replace it with one that reflects a newer change.

## Limits

These tests are small and were written by the skill's author. The planted problems come from areas the skill covers and are stated plainly, so nearly every run finds nearly all of them. Read the results as an illustration of where the skill helps, not as a benchmark.
