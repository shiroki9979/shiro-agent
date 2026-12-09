## Local amendments

These amendments come from the local skill build and take precedence over the steps above where they conflict.

### Round format

Format a round like so, in place of the upstream round format and its markers:

```
**Q1 - <question title>**

<question body: the decision and its context, asked as an open question>

| Option | Pros | Costs / risks | Fits when |
| :--- | :--- | :--- | :--- |
| A. <option> | ... | ... | ... |
| B. <option> | ... | ... | ... |

**Recommendation:** B. <reason>

---

**Q2 - <question title>**

...
```

- **Title**: names the decision as a neutral topic ("Storage engine for session state"), so the user meets the question before any answer.
- **Wording**: this replaces "Word each question so "yes" accepts your recommended answer." Ask in the body as an open question ("Which storage engine should hold session state?"). A "yes" maps to the Recommendation line, so the question itself stays open.
- **Body**: with two or more discrete options (a go/no-go counts: "do it" vs "leave as is"), use the table, one row per option. The options then live only in the table rows, and the prose above carries the decision and its context. A question that confirms a single path, or asks for an open value, keeps a prose body.
- **Table**: every row is weighted alike, in plain text; the recommendation lives only in the Recommendation line. Pros = what the option gains; Costs / risks = what it costs or could break; Fits when = the conditions under which it is the right choice, in general terms. One line per cell.
- **Recommendation**: closes each question, and is the first place the recommended answer appears. With a table, it names its option by letter.
- **Markers**: plain bold text, exactly as in this section's template.
- **Labels**: translate the template labels into the session's reply language (選項｜優點｜成本／風險｜適用情境, **建議：**), keeping the structure.

### Answers

A bare "yes" to the whole round accepts every Recommendation in it. An answer that names some questions ("Q2: A") settles those, and every question it leaves unnamed takes its Recommendation. Ask again only when an answer is ambiguous.
