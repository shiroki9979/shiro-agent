## Local amendments

These amendments come from the local skill build and take precedence over the steps above where they conflict.

### Round format

Use exactly this round format in place of the one above; each question starts with its bold `Q` line and ends with its bold Recommendation line:

```markdown
**Q1 - <question title>**

<the decision and its context, ending in an open question>

| Option | Pros | Costs / risks | Fits when |
| :--- | :--- | :--- | :--- |
| A. <option> | ... | ... | ... |
| B. <option> | ... | ... | ... |

**Recommendation:** B (<option name>). <reason>

---

**Q2 - <question title>**

...
```

- **Title**: names the decision as a neutral topic ("Storage engine for session state"), so the user meets the question before any answer.
- **Wording**: this replaces `Word each question so "yes" accepts your recommended answer.`
- **Body**: whenever the body weighs alternatives or trade-offs, including go/no-go choices and candidate values, put them in the table, one row per option; the prose above the table carries only the decision and its context. A prose-only body fits a question with nothing to weigh, such as confirming a fact you looked up or asking for a name.
- **Table**: write every row in the same plain style and level of detail. The `Fits when` column states conditions generically ("many processes share it, heavy writes"); whether this project meets them is judged only in the Recommendation line.
- **Recommendation**: closes each question, and is the first place the recommended answer appears. With a table, it names its option by letter and name.
- **Labels**: when the session replies in Traditional Chinese, the column headers become 選項、優點、成本／風險、適用情境 and the closing label becomes **建議：**; `Q1`-style numbers and option letters stay as they are.
- **Numbering**: number questions across the whole session (a new round continues from the last number), so each `Q` number names one question for good.
- **Companion skills**: questions a companion skill raises (glossary conflicts, ADR offers) join the current round as numbered questions in this format.

### Answers

- A bare "yes" to the whole round accepts every Recommendation in it. An answer that names some questions ("Q2: A") settles those, and every question it leaves unnamed takes its Recommendation.
- A reply made only of questions or pushback settles nothing yet: respond, then wait for answers to the round. In a mixed reply, the questions it pushes back on stay open.
- A "no" that names no alternative leaves that question open; a bare "no" to the whole round leaves every question in it open.
- Carry every open question into the next round as a full question in the round format, under its original `Q` number.
- When your response to pushback changes a Recommendation, restate the new Recommendation line; a later "yes" accepts the restated one.
- Open the next round with a one-line recap of what the previous answer settled, marking which questions took their Recommendation by default.
- When the frontier is empty, list every settled decision and ask the user to confirm the shared understanding as a separate step.
