# Kidvive School System - Architecture, Operational & Business Logic Summary

---

## 1. Executive Summary & System Overview

The **Kidvive School System** is an advanced school management and student performance analytics platform developed using Django and REST Framework. It provides role-based workspaces for **Admins**, **Teachers**, and **Students**, centering on continuous learning evaluation, live interactive classes, assignment submissions, daily/weekly/monthly assessments, and dynamic analytical dashboards.

```mermaid
graph TD
    User([User]) -->|Role: ADMIN| AdminDash[Admin Dashboard & Management]
    User -->|Role: TEACHER| TeacherDash[Teacher Workspace & Grading]
    User -->|Role: STUDENT| StudentDash[Student Dashboard & Assessments]

    subgraph Academics
        Course[Course / Class]
        Batch[Batch]
        Subject[Subject]
        Course --- Batch
        Batch --- Subject
    end

    TeacherDash -->|Schedules| LiveClass[Live Class & Attendance]
    TeacherDash -->|Creates| Assignment[Assignments]
    TeacherDash -->|Creates| Exam[Exams: Daily, Weekly, Monthly]

    StudentDash -->|Attends| LiveClass
    StudentDash -->|Submits| AssignmentSubmission[Assignment Submissions]
    StudentDash -->|Takes| ExamSubmission[Exam Submissions]

    AssignmentSubmission -->|Evaluation Engine| EvaluationEngine[Performance Engine: SS, LGS, LCS, Ranks]
    ExamSubmission -->|Evaluation Engine| EvaluationEngine
    LiveClass -->|Evaluation Engine| EvaluationEngine

    EvaluationEngine -->|Reports & Analytics| StudentDash
    EvaluationEngine -->|Class Analytics| AdminDash
```

---

## 2. Core Entities & Data Architecture

### 2.1 User Model (`core.models.User`)
- Extends `AbstractUser`.
- **Roles (`Role.choices`)**:
  - `ADMIN`: Full administrative control over users, courses, batches, subjects, assignments, videos, and system-wide analytics.
  - `TEACHER`: Manages assigned courses/batches, schedules live classes, assigns homework, creates exams, and grades student submissions.
  - `STUDENT`: Takes exams, submits homework, views live/recorded classes, tracks individual progress, ranks, and parent performance reports.
- **Mandatory Requirements**: `email` and `phone` are mandatory for `STUDENT` and `TEACHER`.
- **Approval Lifecycle**: `ADMIN` and `TEACHER` accounts are approved automatically (`is_approved=True`). `STUDENT` accounts require Admin approval before accessing batch-specific academic materials.

### 2.2 Academic Hierarchy
- **`Course`**: Represents the grade/class level (e.g., *Class 9, Class 10, Class 11, Class 12*).
- **`Batch`**: Subdivisions within a course (e.g., *Batch A, Batch B, Batch C*).
- **`Subject`**: Academic subjects (e.g., *Mathematics, Higher Mathematics, Physics, Chemistry, Biology, English, ICT, Bangla*).
- **`TeacherAssignment`**: Maps a Teacher to a specific `(Course, Batch, Subject)` combination (`unique_together = ('teacher', 'course', 'batch', 'subject')`).
- **`StudentProfile`**: Connects a `User` (Role: Student) to a specific `Course` and `Batch`.

### 2.3 Live Classes & Attendance
- **`LiveClass`**: Contains title, meeting link (Google Meet / Zoom), scheduled time, teacher, course, and batch.
  - **Status**: `SCHEDULED`, `IN_PROGRESS`, `COMPLETED`, `CANCELLED`.
- **`Attendance`**: Links `student` and `live_class` (`unique_together = ('student', 'live_class')`).
  - **Status**: `PRESENT`, `ABSENT`.

### 2.4 Assignments & Submissions
- **`Assignment`**: Created by teachers for a Course, Batch, and Subject with a total mark and strict due date.
- **`AssignmentSubmission`**: One per student per assignment (`unique_together = ('assignment', 'student')`).
  - **Status**: `PENDING` (unsubmitted), `SUBMITTED` (submitted by student, awaiting grading), `EVALUATED` (graded and published).

### 2.5 Examination Hierarchy
- **`Exam`**:
  - **Exam Types**:
    - `DAILY_QUICK`: Daily Quick Quizzes (short duration, MCQ based).
    - `WEEKLY_QUIZ`: Weekly Recap Exams with subtypes:
      - `RECAP_4_DAY`: 4-Day Recap Quiz.
      - `RECAP_7_DAY`: 7-Day Recap Quiz.
    - `MONTHLY_RECAP`: Monthly Major Recap / Mock Tests.
- **`ExamQuestion`**: Supports `RADIO` (Multiple Choice with JSON options) and `FILE` (PDF Written Answer Upload).
- **`ExamSubmission`**: Tracks `score`, `percentage`, `teacher_comments`, `status` (`PENDING`, `SUBMITTED`, `EVALUATED`), and `is_published`.
- **`ExamAnswer`**: Links specific questions to the student's selected option or uploaded file and records obtained marks.

### 2.6 Ancillary Models
- **`TeacherReview`**: Student ratings (1–5 stars) and qualitative feedback for assigned teachers.
- **`RecordedVideo`**: Curated YouTube lectures linked to courses and subjects with embedded watch tracking.

---

## 3. Operational & Business Workflows

### 3.1 Student Registration & Batch Allocation Workflow
```mermaid
sequenceDiagram
    autonumber
    actor Student
    actor Admin
    participant System
    Student->>System: Registers (Name, Email, Phone, Course, Password)
    System-->>Student: Account created (is_approved=False)
    Admin->>System: Views Admin Users Queue (Pending Approvals)
    Admin->>System: Assigns Batch & Clicks "Approve"
    System-->>Student: Account activated (is_approved=True) -> Full dashboard access
```

### 3.2 Live Class Scheduling & Attendance Workflow
1. Teacher selects assigned Course and Batch and schedules a class date/time with a meeting link.
2. The class appears on the Student Dashboard with an active countdown timer.
3. During class time, status changes to `IN_PROGRESS`, enabling the "Join Live Now" button.
4. After class completion, status transitions to `COMPLETED`.
5. Teacher enters student attendance on the attendance sheet (`PRESENT` vs `ABSENT`).
6. Attendance metrics are instantly recomputed across the evaluation engine.

### 3.3 Strict Assessment Time-Gating Policy
- **Due Date Cutoff Enforcement**: Students cannot attempt any exam or submit any assignment once the scheduled deadline has passed.
  - *Example*: If an assignment/exam due time is `5:00 PM`, attempting to submit at `5:01 PM` is strictly rejected by the backend.
- **Pending Evaluations Queue**:
  - Teacher Workspace provides a dedicated "Pending Evaluations" panel separating unevaluated assignments (`status=SUBMITTED`) and unevaluated exams (`status=SUBMITTED`).
  - Evaluated grades only factor into student reports when published (`is_published=True`).

---

## 4. Evaluation Strategy & Mathematical Formulas

The evaluation system combines multiple academic and behavioural metrics into unified performance indicators:

```mermaid
graph LR
    subgraph Raw Inputs
        ATT[Attendance in Completed Classes]
        HW[Homework / Assignments]
        DQ[Daily Quick Quizzes]
        WQ4[Weekly 4-Day Recap]
        WQ7[Weekly 7-Day Recap]
        MT[Monthly Major Mock Tests]
    end

    WQ4 -->|40%| WQ[Weekly Quiz Score]
    WQ7 -->|60%| WQ

    ATT -->|15%| SS[Success Score SS / FSS]
    HW -->|15%| SS
    DQ -->|20%| SS
    WQ -->|20%| SS
    MT -->|25%| SS

    SS --> Rank[Batch Rank #]
    SS --> Status[Overall Status Category]

    WQ7 -->|Week-over-Week Diff| LGS[Learning Growth Score LGS]

    ATT -->|30%| LCS[Learning Consistency Score LCS]
    HW -->|25%| LCS
    DQ -->|20%| LCS
    WQ -->|15%| LCS
    OnTime[On-time Submissions] -->|10%| LCS
```

---

### 4.1 Component Calculations

#### 1. Attendance Percentage
$$\text{Attendance \%} = \left( \frac{\text{Present Count in Completed Classes}}{\text{Total Completed Classes for (Course, Batch)}} \right) \times 100$$
*(Note: Cancelled, In-Progress, and Scheduled classes are excluded from the denominator.)*

#### 2. Assignment (Homework) Percentage
$$\text{Assignment \%} = \frac{1}{N_{\text{asgn}}} \sum_{i=1}^{N_{\text{asgn}}} \left( \frac{\text{Obtained Marks}_i}{\text{Total Marks}_i} \times 100 \right)$$
*(Calculated across published evaluated submissions `is_published=True`.)*

#### 3. Daily Quiz Score Percentage
$$\text{Daily Quiz \%} = \text{Average percentage across all evaluated Daily Quick Tests}$$

#### 4. Weekly Recap Exam Percentage
$$\text{Weekly Quiz \%} = \left( \text{Day-4 Quiz Avg \%} \times 0.40 \right) + \left( \text{Day-7 Quiz Avg \%} \times 0.60 \right)$$
- If only Day-4 exists: $\text{Weekly Quiz \%} = \text{Day-4 Avg \%}$
- If only Day-7 exists: $\text{Weekly Quiz \%} = \text{Day-7 Avg \%}$

#### 5. Monthly Recap Test Percentage
$$\text{Monthly Test \%} = \text{Average percentage across all evaluated Monthly Recap Exams}$$

---

### 4.2 Success Score (SS / FSS) & Batch Ranking

The **Success Score (SS)** is the core holistic performance index:

$$\text{SS} = \frac{1}{\sum W} \left( 15 \cdot \text{Attendance} + 15 \cdot \text{Homework} + 20 \cdot \text{Daily Quiz} + 20 \cdot \text{Weekly Quiz} + 25 \cdot \text{Monthly Test} \right)$$

- Weights automatically scale dynamically based on the active components available for that student.
- **Batch Rank**: Students within the same `(Course, Batch)` are ranked in descending order based on their `SS` (calculated to 2 decimal places for tie-breaking).

---

### 4.3 Learning Growth Score (LGS)

Measures week-over-week performance trajectory based on **7-Day Weekly Recap Quizzes**:

$$\text{LGS} = \text{Current Week Recap Avg \%} - \text{Previous Week Recap Avg \%}$$

- Positive trend: displays as `+X.X%` (e.g., `+12.0%`).
- Negative trend: displays as `-X.X%` (e.g., `-3.4%`).
- If fewer than 2 weeks of 7-day quizzes exist: displays as `N/A`.

---

### 4.4 Learning Consistency Score (LCS)

Measures learning diligence, regularity, and punctuality:

$$\text{LCS} = (0.30 \cdot C_{\text{att}}) + (0.25 \cdot C_{\text{hw}}) + (0.20 \cdot C_{\text{quiz}}) + (0.15 \cdot C_{\text{rev}}) + (0.10 \cdot C_{\text{ontime}})$$

Where:
- $C_{\text{att}}$ = $\text{Attendance Consistency} = \left(\frac{\text{Classes Attended}}{\text{Total Completed Classes}}\right) \times 100$
- $C_{\text{hw}}$ = $\text{Homework Consistency} = \left(\frac{\text{Submitted Assignments}}{\text{Total Course Assignments}}\right) \times 100$
- $C_{\text{quiz}}$ = $\text{Quiz Participation} = \left(\frac{\text{Submitted Daily Quizzes}}{\text{Total Daily Quizzes}}\right) \times 100$
- $C_{\text{rev}}$ = $\text{Revision Completion} = \left(\frac{\text{Submitted Weekly Quizzes}}{\text{Total Weekly Quizzes}}\right) \times 100$
- $C_{\text{ontime}}$ = $\text{On-Time Submission Rate} = \left(\frac{\text{Submissions on or before deadline}}{\text{Total Submissions}}\right) \times 100$

---

### 4.5 Subject Performance Breakdown & Weak Subjects

For every subject linked to the student's course:

$$\text{Subject Score} = (0.20 \cdot \text{Subject HW \%}) + (0.25 \cdot \text{Subject Daily Quiz \%}) + (0.25 \cdot \text{Subject Weekly Quiz \%}) + (0.30 \cdot \text{Subject Monthly Test \%})$$

*(Normalized to 100% of available subject components.)*

- **Color Classification in UI**:
  - $\ge 80\%$: `bg-success` (Green)
  - $60\% - 79\%$: `bg-purple` (Purple)
  - $40\% - 59\%$: `bg-warning` (Amber)
  - $< 40\%$: `bg-danger` (Red)
- **Weak Subject Flag**:
  $$\text{Subject Score} < 50.0\% \implies \textbf{Identified as Weak Subject}$$
  *(Highlighted on the Student Dashboard with red alert badge for immediate remedial attention.)*

---

### 4.6 Overall Status Classification Bands

| Score Range | Status Label | UI Visual Badge | Description |
| :--- | :--- | :--- | :--- |
| **90% – 100%** | `Excellent` | Green Badge | Mastery of subject matter and exemplary consistency. |
| **80% – 89.9%** | `Good` | Indigo/Cyan Badge | Strong understanding with minor revision needed. |
| **70% – 79.9%** | `Average` | Blue Badge | Satisfactory performance; consistent practice advised. |
| **60% – 69.9%** | `Needs Improvement` | Warning (Yellow/Orange) | Foundational gaps identified in key assessment areas. |
| **40% – 59.9%** | `Recovery Required` | Dark Warning / Danger | Significant academic risk; requires targeted tutoring. |
| **Below 40%** | `Danger` | Danger (Red) | Critical intervention needed across attendance and exams. |

---

## 5. Visual Dashboard Integration Summary

```
+------------------------------------------------------------------------------------+
|  STUDENT DASHBOARD LAYOUT                                                          |
+------------------------------------------------------------------------------------+
| [ Course & Batch Badge ] | [ Rank #1 of 8 ] | [ Welcome Back, Student Name ]       |
+--------------------+--------------------+--------------------+---------------------+
| 1. Upcoming Class  | 2. Recorded Videos | 3. Assignments     | 4. Examinations     |
| - Countdown Timer  | - Total Videos: 12 | - Countdown Timer  | - Countdown Timer   |
| - Join Live Button | - View Recordings  | - View Homeworks   | - View Quizzes      |
+--------------------+--------------------+--------------------+---------------------+
| LEFT PANEL (Metrics & Subjects)         | RIGHT PANEL (Charts & History)           |
|                                         |                                          |
| [ Success Score: 95.0% ] [ LGS: +3.6% ] | [ Monthly Performance Progress Chart ]   |
| [ Consistency:   87.4% ] [ Rank: #1/8 ] | (Line chart across exam dates of month)  |
| [ Status:    Excellent ] [ Weak: None ] |                                          |
|                                         | [ Attendance Bar Chart (Last 7 Classes) ]|
| [ Attendance Consistency: 100.0% ]      | (Green for Present, Red for Absent)      |
| [ Academic Average Score:  93.9% ]      |                                          |
|                                         | [ Live Class Attendance History List ]   |
| [ Attendance & Submission Stats ]       | - Class topic, batch, date, status       |
| - Daily: 7/7 | Weekly: 6/6 | Monthly: 2/2                                          |
|                                                                                    |
| [ Subject Performance Breakdown ]                                                  |
| - Math (94.2%), Physics (92.5%), Chemistry (95.0%), ... (Color Progress Bars)     |
+------------------------------------------------------------------------------------+
```
