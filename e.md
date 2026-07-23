Everything is working now. 

# Kidvive Student Performance Report

## Formula Summary (Backend Logic)

The teacher enters daily performance data, and the system automatically calculates all scores and generates the parent report.

---

# Attendance Score

```text
Attendance % =
(Present In Classes ÷ Total Completed Classes) × 100
```
N.B: Total Completed Classes and Total Scheduled Classes are diffetrent. Add Scheduled, Cancelled, In-Progress and Completed Flags in Live class models.

---

# Assignment Score

```text
Assignment % =
(Completed Assignment ÷ Total Assigned Assignment) × 100
```

or

```text
Assignment % =
(Total Assignment Marks Obtained ÷ Total Assignment Marks) × 100
```

---

# Daily Quiz Score

```text
Quiz % =
(Total Quiz Marks Obtained ÷ Total Quiz Full Marks) × 100
```

---

# Weekly Recap Score (Quiz)

```text
Weekly Quiz Score % =
(Day-4 Quiz × 40%)
+
(Day-7 Quiz × 60%)
```

---

# Monthly Recap Score

```text
Monthly score % =
(Total Marks Obtained ÷ Total Marks) × 100
```

---

# Subject Performance

```text
Subject Score =
(Assignment × 20%)
+
(Daily Quiz × 25%)
+
(Weekly Quiz × 25%)
+
(Monthly Test × 30%)
```

---

# Success Score (SS)

Overall learning performance.

```text
SS=
(Attendance × 15%)
+
(Homework × 15%)
+
(Daily Quiz × 20%)
+
(Weekly Revision × 20%)
+
(Monthly Test × 25%)
```

---

# Learning Growth Score (LGS)

Shows monthly improvement.

```text
LGS =
Current Month SS − Previous Month SS
```

Example:

```text
75 → 87

LGS = +12
```

---

# Learning Consistency Score (LCS)

Measures learning consistency.

```text
LCS =
(Attendance Consistency × 30%)
+
(Homework Consistency × 25%)
+
(Quiz Participation × 20%)
+
(Revision Completion × 15%)
+
(On-time Submission × 10%)
```

---

# Overall Status

```text
90–100  = Excellent

80–89   = Good

70–79   = Average

60–69   = Needs Improvement

Below 60 = Recovery Required

Below 40 = Danger
```

---

# Weak Subjects

The system automatically identifies the lowest-performing subjects. Average score of a subject below than 50% is considered weak.

```text
Subject's score < 50%
```

---

# Batch Rank

```text
Rank =
Student Position
based on FSS
within the same Batch
```

Update the evaluation logic as instructed above. Now:

- You may need to add flags for live class models : Scheduled, Cancelled, In-Progress and Completed.
- Student's dashboard landing page will be re-written.
- Upcoming live classes card will have the list of scheduled and in-progress flagged classes.
- Completed classes are on the all live classes table.
- New type of exam "Weekly Quiz Tests" will be created by the teacher in the exams section. This type of exam have only radio answers just like the daily quiz tests. Weekly tests are of two types: 4-day Recap and 7-day Recap. Should be selectable at the time of creating weekly test.
- Students can not submit any assignment or attempt any exam if due date+time is over. Note that, student should not be able to attempt any assignment or exam in 5:01PM if the due time is 5:00PM of the same day.
- Teachers should see un-evaluated assignments/quizzes on a separate section.