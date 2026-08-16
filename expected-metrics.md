# Kidvive School System - Expected Metrics Database Reference

This document provides the **exact expected values** for every student in the database populated by `dummy_test_data.py` according to the system's evaluation engine.
You can use this reference to manually cross-check and verify what is in `db.sqlite3` against expected calculations.

---

## Table of Contents
1. [Performance Tiers & Generation Design](#1-performance-tiers--generation-design)
2. [Comprehensive Student Metrics Tables by Course & Batch](#2-comprehensive-student-metrics-tables)
   - [Class 10 - Batch A](#class-10-batch-a)
   - [Class 10 - Batch B](#class-10-batch-b)
   - [Class 10 - Batch C](#class-10-batch-c)
   - [Class 11 - Batch A](#class-11-batch-a)
   - [Class 11 - Batch B](#class-11-batch-b)
   - [Class 11 - Batch C](#class-11-batch-c)
   - [Class 12 - Batch A](#class-12-batch-a)
   - [Class 12 - Batch B](#class-12-batch-b)
   - [Class 12 - Batch C](#class-12-batch-c)
   - [Class 9 - Batch A](#class-9-batch-a)
   - [Class 9 - Batch B](#class-9-batch-b)
   - [Class 9 - Batch C](#class-9-batch-c)
   - [Pending Admin Approvals](#pending-admin-approvals)
3. [Detailed Calculation Walkthroughs by Performance Tier](#3-detailed-calculation-walkthroughs)
4. [Summary Analytics Matrix](#4-summary-analytics-matrix)

---

## 1. Performance Tiers & Generation Design

In `dummy_test_data.py`, 100 students are distributed across 12 Course + Batch combinations (plus 5 unapproved pending accounts) using 5 distinct performance profile tiers:
- **Tier 0 (Top Performer)**: Marks 85–100%, Attendance 95–100%, Rank #1–#2, Status `Excellent`.
- **Tier 1 (Good Performer)**: Marks 75–90%, Attendance 85–100%, Rank #2–#4, Status `Good` / `Excellent`.
- **Tier 2 (Average Performer)**: Marks 60–80%, Attendance 70–85%, Rank #4–#6, Status `Good` / `Average`.
- **Tier 3 (Specific Weak-Subject Student)**: Strong in core subjects (70–85%), but specifically underperforms in *Physics* and *Higher Mathematics* (30–48%), triggering the `< 50%` **Weak Subjects** dashboard card.
- **Tier 4 (Struggling / Recovery Student)**: Marks 35–60%, Attendance 40–75%, Rank #8, Status `Recovery Required`.
- **Pending Accounts (`student_96` to `student_100`)**: Unapproved accounts with no assigned batch, populating the Admin Dashboard approval queue.

---

## 2. Comprehensive Student Metrics Tables

### Class 10 - Batch A
**Total Students in Batch**: `8`

| Rank | Username | Student Name | Email | Success Score (SS) | Academic Avg | Att. % | LCS % | LGS % | Status | Weak Subjects (<50%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **#1** | `student_4` | Mehnaz Hasan | `student4@kidvive.com` | **95.5%** | 94.4% | 100.0% | 87.4% | `+5.0%` | `Excellent` | None |
| **#2** | `student_64` | Jannat Alam | `student64@kidvive.com` | **92.0%** | 92.8% | 87.5% | 83.7% | `+10.0%` | `Excellent` | None |
| **#3** | `student_16` | Adnan Ahmed | `student16@kidvive.com` | **87.0%** | 84.4% | 100.0% | 87.4% | `+10.8%` | `Good` | None |
| **#4** | `student_76` | Imran Hasan | `student76@kidvive.com` | **86.8%** | 84.2% | 100.0% | 87.4% | `+6.0%` | `Good` | None |
| **#5** | `student_28` | Rakib Sarker | `student28@kidvive.com` | **74.6%** | 72.0% | 87.5% | 83.7% | `+11.4%` | `Average` | None |
| **#6** | `student_88` | Mehnaz Ahmed | `student88@kidvive.com` | **73.4%** | 70.9% | 87.5% | 83.7% | `+5.2%` | `Average` | None |
| **#7** | `student_40` | Maliha Mahmud | `student40@kidvive.com` | **71.7%** | 70.3% | 75.0% | 79.9% | `+58.6%` | `Average` | Higher Mathematics (39.1%), Physics (40.9%) |
| **#8** | `student_52` | Tanvir Rahman | `student52@kidvive.com` | **47.7%** | 47.3% | 50.0% | 72.4% | `-8.4%` | `Recovery Required` | Mathematics (48.5%), Physics (48.4%), Chemistry (45.6%), Biology (44.4%), English (43.2%), ICT (44.0%), Bangla (46.9%) |


### Class 10 - Batch B
**Total Students in Batch**: `8`

| Rank | Username | Student Name | Email | Success Score (SS) | Academic Avg | Att. % | LCS % | LGS % | Status | Weak Subjects (<50%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **#1** | `student_5` | Humaira Islam | `student5@kidvive.com` | **95.2%** | 94.0% | 100.0% | 87.4% | `-3.4%` | `Excellent` | None |
| **#2** | `student_65` | Farzana Islam | `student65@kidvive.com` | **91.9%** | 92.9% | 87.5% | 83.7% | `+1.0%` | `Excellent` | None |
| **#3** | `student_17` | Mahir Sarker | `student17@kidvive.com` | **87.4%** | 85.0% | 100.0% | 87.4% | `+10.4%` | `Good` | None |
| **#4** | `student_77` | Sumaiya Rahman | `student77@kidvive.com` | **86.6%** | 84.2% | 100.0% | 87.4% | `+7.0%` | `Good` | None |
| **#5** | `student_89` | Humaira Sarker | `student89@kidvive.com` | **74.4%** | 71.9% | 87.5% | 83.7% | `+14.6%` | `Average` | None |
| **#6** | `student_41` | Bushra Chowdhury | `student41@kidvive.com` | **73.3%** | 69.8% | 87.5% | 83.7% | `+52.4%` | `Average` | Higher Mathematics (37.0%), Physics (38.2%) |
| **#7** | `student_29` | Mahir Hossain | `student29@kidvive.com` | **72.7%** | 72.2% | 75.0% | 79.9% | `+14.2%` | `Average` | None |
| **#8** | `student_53` | Shahriar Kabir | `student53@kidvive.com` | **51.7%** | 47.0% | 75.0% | 79.9% | `-4.0%` | `Recovery Required` | Mathematics (48.0%), Higher Mathematics (45.1%), Physics (45.1%), Biology (43.4%), English (46.1%), ICT (43.1%), Bangla (49.5%) |


### Class 10 - Batch C
**Total Students in Batch**: `8`

| Rank | Username | Student Name | Email | Success Score (SS) | Academic Avg | Att. % | LCS % | LGS % | Status | Weak Subjects (<50%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **#1** | `student_66` | Farzana Hasan | `student66@kidvive.com` | **94.4%** | 93.3% | 100.0% | 87.4% | `+7.8%` | `Excellent` | None |
| **#2** | `student_6` | Tahmid Hasan | `student6@kidvive.com` | **92.5%** | 91.2% | 100.0% | 87.4% | `+2.6%` | `Excellent` | None |
| **#3** | `student_18` | Tanvir Islam | `student18@kidvive.com` | **87.5%** | 85.0% | 100.0% | 87.4% | `-5.8%` | `Good` | None |
| **#4** | `student_78` | Imran Akter | `student78@kidvive.com` | **85.4%** | 82.7% | 100.0% | 87.4% | `-1.8%` | `Good` | None |
| **#5** | `student_42` | Tanvir Chowdhury | `student42@kidvive.com` | **74.2%** | 68.8% | 100.0% | 87.4% | `+53.2%` | `Average` | Higher Mathematics (37.4%), Physics (37.2%) |
| **#6** | `student_30` | Samiya Hasan | `student30@kidvive.com` | **74.2%** | 71.7% | 87.5% | 83.7% | `+1.0%` | `Average` | None |
| **#7** | `student_90` | Humaira Karim | `student90@kidvive.com` | **71.8%** | 71.2% | 75.0% | 79.9% | `+6.0%` | `Average` | None |
| **#8** | `student_54` | Sumaiya Ahmed | `student54@kidvive.com` | **44.4%** | 46.1% | 37.5% | 68.7% | `-0.6%` | `Recovery Required` | Mathematics (46.3%), Physics (46.5%), Chemistry (42.0%), Biology (47.2%), English (48.3%), ICT (47.5%), Bangla (42.7%) |


### Class 11 - Batch A
**Total Students in Batch**: `8`

| Rank | Username | Student Name | Email | Success Score (SS) | Academic Avg | Att. % | LCS % | LGS % | Status | Weak Subjects (<50%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **#1** | `student_67` | Nabil Bhuiyan | `student67@kidvive.com` | **95.4%** | 94.3% | 100.0% | 87.4% | `+1.0%` | `Excellent` | None |
| **#2** | `student_7` | Nusrat Akter | `student7@kidvive.com` | **93.5%** | 92.5% | 100.0% | 87.4% | `+10.0%` | `Excellent` | None |
| **#3** | `student_19` | Bushra Ahmed | `student19@kidvive.com` | **85.7%** | 85.1% | 87.5% | 83.7% | `-2.8%` | `Good` | None |
| **#4** | `student_79` | Sadia Hasan | `student79@kidvive.com` | **83.1%** | 84.6% | 75.0% | 79.9% | `+6.8%` | `Good` | None |
| **#5** | `student_31` | Rakib Akter | `student31@kidvive.com` | **74.2%** | 69.6% | 100.0% | 87.4% | `+9.0%` | `Average` | None |
| **#6** | `student_91` | Bushra Islam | `student91@kidvive.com` | **71.8%** | 71.3% | 75.0% | 79.9% | `+13.4%` | `Average` | None |
| **#7** | `student_43` | Farzana Kabir | `student43@kidvive.com` | **65.2%** | 64.1% | 75.0% | 79.9% | `+49.6%` | `Needs Improvement` | Higher Mathematics (36.7%), Physics (39.7%) |
| **#8** | `student_55` | Asif Karim | `student55@kidvive.com` | **52.3%** | 47.6% | 75.0% | 79.9% | `-18.0%` | `Recovery Required` | Mathematics (42.9%), Physics (48.1%), Chemistry (46.8%), Biology (47.9%), English (42.3%), ICT (49.4%), Bangla (48.2%) |


### Class 11 - Batch B
**Total Students in Batch**: `8`

| Rank | Username | Student Name | Email | Success Score (SS) | Academic Avg | Att. % | LCS % | LGS % | Status | Weak Subjects (<50%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **#1** | `student_68` | Fatima Chowdhury | `student68@kidvive.com` | **93.3%** | 94.3% | 87.5% | 83.7% | `+1.4%` | `Excellent` | None |
| **#2** | `student_8` | Tahmid Hossain | `student8@kidvive.com` | **92.9%** | 91.6% | 100.0% | 87.4% | `+2.0%` | `Excellent` | None |
| **#3** | `student_20` | Adnan Hasan | `student20@kidvive.com` | **87.0%** | 84.3% | 100.0% | 87.4% | `-0.2%` | `Good` | None |
| **#4** | `student_80` | Zubair Akter | `student80@kidvive.com` | **83.1%** | 84.7% | 75.0% | 79.9% | `-7.4%` | `Good` | None |
| **#5** | `student_92` | Mehnaz Islam | `student92@kidvive.com` | **76.1%** | 71.6% | 100.0% | 87.4% | `-0.8%` | `Average` | None |
| **#6** | `student_32` | Rakib Miah | `student32@kidvive.com` | **71.6%** | 73.2% | 62.5% | 76.2% | `+4.0%` | `Average` | None |
| **#7** | `student_44` | Humaira Mahmud | `student44@kidvive.com` | **71.4%** | 67.9% | 87.5% | 83.7% | `+38.6%` | `Average` | Higher Mathematics (40.2%), Physics (36.7%) |
| **#8** | `student_56` | Rakib Miah | `student56@kidvive.com` | **50.5%** | 48.3% | 62.5% | 76.2% | `+3.0%` | `Recovery Required` | Mathematics (47.7%), Higher Mathematics (45.9%), Physics (43.4%), English (48.3%), Bangla (45.1%) |


### Class 11 - Batch C
**Total Students in Batch**: `8`

| Rank | Username | Student Name | Email | Success Score (SS) | Academic Avg | Att. % | LCS % | LGS % | Status | Weak Subjects (<50%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **#1** | `student_9` | Arman Akter | `student9@kidvive.com` | **94.5%** | 93.4% | 100.0% | 87.4% | `+3.4%` | `Excellent` | None |
| **#2** | `student_69` | Arif Bhuiyan | `student69@kidvive.com` | **94.5%** | 93.6% | 100.0% | 87.4% | `-4.2%` | `Excellent` | None |
| **#3** | `student_81` | Fatima Islam | `student81@kidvive.com` | **86.7%** | 84.2% | 100.0% | 87.4% | `+7.8%` | `Good` | None |
| **#4** | `student_21` | Asif Sarker | `student21@kidvive.com` | **86.4%** | 84.1% | 100.0% | 87.4% | `+4.4%` | `Good` | None |
| **#5** | `student_93` | Lamia Uddin | `student93@kidvive.com` | **76.4%** | 71.8% | 100.0% | 87.4% | `+4.6%` | `Average` | None |
| **#6** | `student_45` | Jannat Akter | `student45@kidvive.com` | **71.0%** | 69.4% | 75.0% | 79.9% | `+50.8%` | `Average` | Higher Mathematics (34.8%), Physics (36.7%) |
| **#7** | `student_33` | Adnan Kabir | `student33@kidvive.com` | **70.7%** | 72.2% | 62.5% | 76.2% | `-1.0%` | `Average` | None |
| **#8** | `student_57` | Sadia Kabir | `student57@kidvive.com` | **42.9%** | 46.4% | 25.0% | 64.9% | `-6.0%` | `Recovery Required` | Higher Mathematics (47.4%), Physics (46.5%), Biology (46.6%), English (42.4%), ICT (45.6%) |


### Class 12 - Batch A
**Total Students in Batch**: `8`

| Rank | Username | Student Name | Email | Success Score (SS) | Academic Avg | Att. % | LCS % | LGS % | Status | Weak Subjects (<50%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **#1** | `student_10` | Rayhan Kabir | `student10@kidvive.com` | **94.5%** | 93.4% | 100.0% | 87.4% | `+4.8%` | `Excellent` | None |
| **#2** | `student_70` | Rakib Kabir | `student70@kidvive.com` | **93.3%** | 92.3% | 100.0% | 87.4% | `+8.4%` | `Excellent` | None |
| **#3** | `student_22` | Fahim Hasan | `student22@kidvive.com` | **86.6%** | 84.1% | 100.0% | 87.4% | `+6.4%` | `Good` | None |
| **#4** | `student_82` | Sumaiya Hasan | `student82@kidvive.com` | **85.9%** | 83.4% | 100.0% | 87.4% | `+7.2%` | `Good` | None |
| **#5** | `student_34` | Imran Uddin | `student34@kidvive.com` | **73.5%** | 71.1% | 87.5% | 83.7% | `+10.4%` | `Average` | None |
| **#6** | `student_94` | Mehnaz Akter | `student94@kidvive.com` | **71.8%** | 71.1% | 75.0% | 79.9% | `+6.6%` | `Average` | None |
| **#7** | `student_46` | Arif Bhuiyan | `student46@kidvive.com` | **66.6%** | 65.3% | 75.0% | 79.9% | `+57.6%` | `Needs Improvement` | Higher Mathematics (37.3%), Physics (43.7%) |
| **#8** | `student_58` | Sultana Ahmed | `student58@kidvive.com` | **49.7%** | 46.8% | 62.5% | 76.2% | `-1.2%` | `Recovery Required` | Mathematics (42.3%), Higher Mathematics (40.6%), Physics (48.7%), Chemistry (43.9%), English (40.7%), ICT (45.5%) |


### Class 12 - Batch B
**Total Students in Batch**: `8`

| Rank | Username | Student Name | Email | Success Score (SS) | Academic Avg | Att. % | LCS % | LGS % | Status | Weak Subjects (<50%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **#1** | `student_11` | Sadia Khan | `student11@kidvive.com` | **94.9%** | 93.9% | 100.0% | 87.4% | `+1.2%` | `Excellent` | None |
| **#2** | `student_71` | Humaira Hossain | `student71@kidvive.com` | **94.5%** | 93.4% | 100.0% | 87.4% | `+9.0%` | `Excellent` | None |
| **#3** | `student_23` | Anika Akter | `student23@kidvive.com` | **87.4%** | 84.6% | 100.0% | 87.4% | `+2.8%` | `Good` | None |
| **#4** | `student_83` | Farzana Kabir | `student83@kidvive.com` | **84.9%** | 84.4% | 87.5% | 83.7% | `-1.2%` | `Good` | None |
| **#5** | `student_95` | Fahim Hossain | `student95@kidvive.com` | **72.6%** | 72.0% | 75.0% | 79.9% | `+4.6%` | `Average` | None |
| **#6** | `student_35` | Zubair Akter | `student35@kidvive.com` | **72.1%** | 71.4% | 75.0% | 79.9% | `+3.6%` | `Average` | None |
| **#7** | `student_47` | Nabil Islam | `student47@kidvive.com` | **68.3%** | 65.1% | 87.5% | 83.7% | `+44.8%` | `Needs Improvement` | Higher Mathematics (37.3%), Physics (40.0%) |
| **#8** | `student_59` | Afsana Hossain | `student59@kidvive.com` | **51.1%** | 48.8% | 62.5% | 76.2% | `+6.2%` | `Recovery Required` | Higher Mathematics (42.1%), Physics (48.7%), Biology (46.6%), English (49.4%), Bangla (47.0%) |


### Class 12 - Batch C
**Total Students in Batch**: `7`

| Rank | Username | Student Name | Email | Success Score (SS) | Academic Avg | Att. % | LCS % | LGS % | Status | Weak Subjects (<50%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **#1** | `student_72` | Fahim Alam | `student72@kidvive.com` | **93.6%** | 92.4% | 100.0% | 87.4% | `+4.0%` | `Excellent` | None |
| **#2** | `student_12` | Humaira Uddin | `student12@kidvive.com` | **93.3%** | 92.3% | 100.0% | 87.4% | `+2.0%` | `Excellent` | None |
| **#3** | `student_84` | Maliha Hossain | `student84@kidvive.com` | **86.4%** | 83.8% | 100.0% | 87.4% | `+3.6%` | `Good` | None |
| **#4** | `student_24` | Asif Hasan | `student24@kidvive.com` | **83.6%** | 83.0% | 87.5% | 83.7% | `-2.0%` | `Good` | None |
| **#5** | `student_48` | Shahriar Chowdhury | `student48@kidvive.com` | **74.4%** | 69.1% | 100.0% | 87.4% | `+41.8%` | `Average` | Higher Mathematics (39.6%), Physics (41.5%) |
| **#6** | `student_36` | Anika Uddin | `student36@kidvive.com` | **73.3%** | 70.8% | 87.5% | 83.7% | `+1.8%` | `Average` | None |
| **#7** | `student_60` | Tasnim Sarker | `student60@kidvive.com` | **51.1%** | 48.7% | 62.5% | 76.2% | `+8.6%` | `Recovery Required` | Mathematics (49.7%), Higher Mathematics (47.0%), Chemistry (48.8%), Biology (43.0%), English (47.7%), ICT (49.1%) |


### Class 9 - Batch A
**Total Students in Batch**: `8`

| Rank | Username | Student Name | Email | Success Score (SS) | Academic Avg | Att. % | LCS % | LGS % | Status | Weak Subjects (<50%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **#1** | `student_1` | Shahriar Rahman | `student1@kidvive.com` | **95.0%** | 93.9% | 100.0% | 87.4% | `+3.6%` | `Excellent` | None |
| **#2** | `student_61` | Rakib Rahman | `student61@kidvive.com` | **93.0%** | 94.0% | 87.5% | 83.7% | `+5.6%` | `Excellent` | None |
| **#3** | `student_73` | Lamia Sarker | `student73@kidvive.com` | **86.7%** | 84.0% | 100.0% | 87.4% | `+2.2%` | `Good` | None |
| **#4** | `student_13` | Samiya Chowdhury | `student13@kidvive.com` | **84.8%** | 84.3% | 87.5% | 83.7% | `-1.0%` | `Good` | None |
| **#5** | `student_85` | Arif Bhuiyan | `student85@kidvive.com` | **75.1%** | 72.5% | 87.5% | 83.7% | `+0.4%` | `Average` | None |
| **#6** | `student_25` | Imran Ahmed | `student25@kidvive.com` | **71.0%** | 70.2% | 75.0% | 79.9% | `+8.4%` | `Average` | None |
| **#7** | `student_37` | Lamia Kabir | `student37@kidvive.com` | **68.1%** | 64.9% | 87.5% | 83.7% | `+49.2%` | `Needs Improvement` | Higher Mathematics (37.1%), Physics (39.9%) |
| **#8** | `student_49` | Rakib Karim | `student49@kidvive.com` | **49.5%** | 47.0% | 62.5% | 76.2% | `-6.6%` | `Recovery Required` | Mathematics (42.1%), Higher Mathematics (48.0%), Chemistry (44.4%), Biology (44.2%), English (48.7%), ICT (47.0%), Bangla (45.9%) |


### Class 9 - Batch B
**Total Students in Batch**: `8`

| Rank | Username | Student Name | Email | Success Score (SS) | Academic Avg | Att. % | LCS % | LGS % | Status | Weak Subjects (<50%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **#1** | `student_62` | Rafi Bhuiyan | `student62@kidvive.com` | **93.8%** | 92.7% | 100.0% | 87.4% | `+7.0%` | `Excellent` | None |
| **#2** | `student_2` | Samiya Akter | `student2@kidvive.com` | **93.2%** | 92.1% | 100.0% | 87.4% | `+4.0%` | `Excellent` | None |
| **#3** | `student_74` | Rayhan Miah | `student74@kidvive.com` | **86.4%** | 83.9% | 100.0% | 87.4% | `-1.6%` | `Good` | None |
| **#4** | `student_14` | Nusrat Uddin | `student14@kidvive.com` | **84.6%** | 83.9% | 87.5% | 83.7% | `+8.4%` | `Good` | None |
| **#5** | `student_26` | Adnan Kabir | `student26@kidvive.com` | **71.6%** | 71.1% | 75.0% | 79.9% | `-4.2%` | `Average` | None |
| **#6** | `student_86` | Farzana Bhuiyan | `student86@kidvive.com` | **71.3%** | 70.8% | 75.0% | 79.9% | `+3.4%` | `Average` | None |
| **#7** | `student_38` | Fatima Hossain | `student38@kidvive.com` | **63.6%** | 64.5% | 62.5% | 76.2% | `+41.6%` | `Needs Improvement` | Higher Mathematics (40.7%), Physics (37.1%) |
| **#8** | `student_50` | Fatima Mahmud | `student50@kidvive.com` | **51.8%** | 49.2% | 62.5% | 76.2% | `+14.2%` | `Recovery Required` | Mathematics (49.4%), Higher Mathematics (42.6%), Physics (48.6%), English (45.9%), ICT (43.8%) |


### Class 9 - Batch C
**Total Students in Batch**: `8`

| Rank | Username | Student Name | Email | Success Score (SS) | Academic Avg | Att. % | LCS % | LGS % | Status | Weak Subjects (<50%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **#1** | `student_63` | Tahmid Ahmed | `student63@kidvive.com` | **93.5%** | 92.5% | 100.0% | 87.4% | `+3.6%` | `Excellent` | None |
| **#2** | `student_3` | Imran Chowdhury | `student3@kidvive.com` | **91.6%** | 92.4% | 87.5% | 83.7% | `+3.0%` | `Excellent` | None |
| **#3** | `student_75` | Shahriar Akter | `student75@kidvive.com` | **86.6%** | 83.8% | 100.0% | 87.4% | `+1.4%` | `Good` | None |
| **#4** | `student_15` | Mehnaz Hasan | `student15@kidvive.com` | **85.8%** | 83.3% | 100.0% | 87.4% | `-2.0%` | `Good` | None |
| **#5** | `student_27` | Bushra Sarker | `student27@kidvive.com` | **75.6%** | 71.3% | 100.0% | 87.4% | `-1.4%` | `Average` | None |
| **#6** | `student_87` | Arman Hossain | `student87@kidvive.com` | **73.0%** | 70.6% | 87.5% | 83.7% | `+3.4%` | `Average` | None |
| **#7** | `student_39` | Rafi Hossain | `student39@kidvive.com` | **67.4%** | 64.1% | 87.5% | 83.7% | `+43.6%` | `Needs Improvement` | Higher Mathematics (39.7%), Physics (35.9%) |
| **#8** | `student_51` | Adnan Miah | `student51@kidvive.com` | **52.0%** | 47.6% | 75.0% | 79.9% | `+12.6%` | `Recovery Required` | Higher Mathematics (48.6%), Physics (47.7%), Chemistry (48.2%), Biology (49.6%), English (44.6%), ICT (43.8%), Bangla (42.5%) |


### Pending Admin Approvals
**Total Pending Students**: `5`

| Username | Student Name | Email | Phone | Assigned Course | Batch Status | Account Approved | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `student_96` | Rayhan Chowdhury | `student96@kidvive.com` | `+8801811000096` | Class 12 | *Unassigned* | `False` | `Pending Approval` |
| `student_97` | Sultana Kabir | `student97@kidvive.com` | `+8801811000097` | Class 12 | *Unassigned* | `False` | `Pending Approval` |
| `student_98` | Farzana Hasan | `student98@kidvive.com` | `+8801811000098` | Class 12 | *Unassigned* | `False` | `Pending Approval` |
| `student_99` | Mehnaz Islam | `student99@kidvive.com` | `+8801811000099` | Class 9 | *Unassigned* | `False` | `Pending Approval` |
| `student_100` | Nabil Akter | `student100@kidvive.com` | `+8801811000100` | Class 10 | *Unassigned* | `False` | `Pending Approval` |


---

## 3. Detailed Calculation Walkthroughs

### Tier 0: Top Performer Walkthrough (`student_1` in Class 9 Batch A)
- **Student**: Shahriar Rahman (`student_1`)
- **Course & Batch**: Class 9 - Batch A
- **Calculated Rank**: `#1 of 8`
- **Success Score (SS)**: ` 95.0% `
- **Learning Consistency Score (LCS)**: ` 87.4% `
- **Learning Growth Score (LGS)**: ` +3.6% `
- **Attendance Consistency**: ` 100.0% `
- **Academic Average**: ` 93.9% `
- **Overall Status**: ` Excellent `
- **Weak Subjects**: None (All subjects ≥ 50%)

**Evaluation Breakdown**:
1. **Attendance Component (15% weight)**: Completed classes attended / total completed.
2. **Homework / Assignment Component (15% weight)**: Evaluated homework marks average.
3. **Daily Quick Quiz Component (20% weight)**: MCQs percentage average across month.
4. **Weekly Recap Quiz Component (20% weight)**: `(Day-4 Quiz × 40%) + (Day-7 Quiz × 60%)`.
5. **Monthly Major Mock Component (25% weight)**: Monthly examination score.
$$\text{SS} = (0.15 \times \text{Att}) + (0.15 \times \text{HW}) + (0.20 \times \text{Daily}) + (0.20 \times \text{Weekly}) + (0.25 \times \text{Monthly}) = 95.0\%$$

### Tier 1: Good Performer Walkthrough (`student_13` in Class 9 Batch A)
- **Student**: Samiya Chowdhury (`student_13`)
- **Course & Batch**: Class 9 - Batch A
- **Calculated Rank**: `#4 of 8`
- **Success Score (SS)**: ` 84.8% `
- **Learning Consistency Score (LCS)**: ` 83.7% `
- **Learning Growth Score (LGS)**: ` -1.0% `
- **Attendance Consistency**: ` 87.5% `
- **Academic Average**: ` 84.3% `
- **Overall Status**: ` Good `
- **Weak Subjects**: None (All subjects ≥ 50%)

**Evaluation Breakdown**:
1. **Attendance Component (15% weight)**: Completed classes attended / total completed.
2. **Homework / Assignment Component (15% weight)**: Evaluated homework marks average.
3. **Daily Quick Quiz Component (20% weight)**: MCQs percentage average across month.
4. **Weekly Recap Quiz Component (20% weight)**: `(Day-4 Quiz × 40%) + (Day-7 Quiz × 60%)`.
5. **Monthly Major Mock Component (25% weight)**: Monthly examination score.
$$\text{SS} = (0.15 \times \text{Att}) + (0.15 \times \text{HW}) + (0.20 \times \text{Daily}) + (0.20 \times \text{Weekly}) + (0.25 \times \text{Monthly}) = 84.8\%$$

### Tier 2: Average Performer Walkthrough (`student_25` in Class 9 Batch A)
- **Student**: Imran Ahmed (`student_25`)
- **Course & Batch**: Class 9 - Batch A
- **Calculated Rank**: `#6 of 8`
- **Success Score (SS)**: ` 71.0% `
- **Learning Consistency Score (LCS)**: ` 79.9% `
- **Learning Growth Score (LGS)**: ` +8.4% `
- **Attendance Consistency**: ` 75.0% `
- **Academic Average**: ` 70.2% `
- **Overall Status**: ` Average `
- **Weak Subjects**: None (All subjects ≥ 50%)

**Evaluation Breakdown**:
1. **Attendance Component (15% weight)**: Completed classes attended / total completed.
2. **Homework / Assignment Component (15% weight)**: Evaluated homework marks average.
3. **Daily Quick Quiz Component (20% weight)**: MCQs percentage average across month.
4. **Weekly Recap Quiz Component (20% weight)**: `(Day-4 Quiz × 40%) + (Day-7 Quiz × 60%)`.
5. **Monthly Major Mock Component (25% weight)**: Monthly examination score.
$$\text{SS} = (0.15 \times \text{Att}) + (0.15 \times \text{HW}) + (0.20 \times \text{Daily}) + (0.20 \times \text{Weekly}) + (0.25 \times \text{Monthly}) = 71.0\%$$

### Tier 3: Specific Weak Subjects Walkthrough (`student_37` in Class 9 Batch A)
- **Student**: Lamia Kabir (`student_37`)
- **Course & Batch**: Class 9 - Batch A
- **Calculated Rank**: `#7 of 8`
- **Success Score (SS)**: ` 68.1% `
- **Learning Consistency Score (LCS)**: ` 83.7% `
- **Learning Growth Score (LGS)**: ` +49.2% `
- **Attendance Consistency**: ` 87.5% `
- **Academic Average**: ` 64.9% `
- **Overall Status**: ` Needs Improvement `
- **Weak Subjects**: Higher Mathematics (37.1%), Physics (39.9%)

**Evaluation Breakdown**:
1. **Attendance Component (15% weight)**: Completed classes attended / total completed.
2. **Homework / Assignment Component (15% weight)**: Evaluated homework marks average.
3. **Daily Quick Quiz Component (20% weight)**: MCQs percentage average across month.
4. **Weekly Recap Quiz Component (20% weight)**: `(Day-4 Quiz × 40%) + (Day-7 Quiz × 60%)`.
5. **Monthly Major Mock Component (25% weight)**: Monthly examination score.
$$\text{SS} = (0.15 \times \text{Att}) + (0.15 \times \text{HW}) + (0.20 \times \text{Daily}) + (0.20 \times \text{Weekly}) + (0.25 \times \text{Monthly}) = 68.1\%$$

### Tier 4: Struggling / Recovery Walkthrough (`student_49` in Class 9 Batch A)
- **Student**: Rakib Karim (`student_49`)
- **Course & Batch**: Class 9 - Batch A
- **Calculated Rank**: `#8 of 8`
- **Success Score (SS)**: ` 49.5% `
- **Learning Consistency Score (LCS)**: ` 76.2% `
- **Learning Growth Score (LGS)**: ` -6.6% `
- **Attendance Consistency**: ` 62.5% `
- **Academic Average**: ` 47.0% `
- **Overall Status**: ` Recovery Required `
- **Weak Subjects**: Mathematics (42.1%), Higher Mathematics (48.0%), Chemistry (44.4%), Biology (44.2%), English (48.7%), ICT (47.0%), Bangla (45.9%)

**Evaluation Breakdown**:
1. **Attendance Component (15% weight)**: Completed classes attended / total completed.
2. **Homework / Assignment Component (15% weight)**: Evaluated homework marks average.
3. **Daily Quick Quiz Component (20% weight)**: MCQs percentage average across month.
4. **Weekly Recap Quiz Component (20% weight)**: `(Day-4 Quiz × 40%) + (Day-7 Quiz × 60%)`.
5. **Monthly Major Mock Component (25% weight)**: Monthly examination score.
$$\text{SS} = (0.15 \times \text{Att}) + (0.15 \times \text{HW}) + (0.20 \times \text{Daily}) + (0.20 \times \text{Weekly}) + (0.25 \times \text{Monthly}) = 49.5\%$$

---

## 4. Summary Analytics Matrix

| Metric Category | Count / Distribution | Verification Notes |
| :--- | :--- | :--- |
| **Total Users** | `111` | 1 Superuser Admin, 10 Teachers, 100 Students |
| **Approved Active Students** | `95` | Distributed across 12 Course+Batch pairs (7–8 per batch) |
| **Pending Students** | `5` | `student_96` to `student_100` awaiting admin approval |
| **Status: Excellent (≥90%)** | `24 students` | Top of batch ranks (#1, #2) |
| **Status: Good (80–89%)** | `24 students` | Solid performance ranks (#3, #4) |
| **Status: Average (70–79%)** | `27 students` | Mid-tier ranks (#5, #6) |
| **Status: Needs Improvement (60–69%)** | `8 students` | Rank #7 with specific weak subjects |
| **Status: Recovery Required (40–59%)** | `12 students` | Rank #8 with multiple weak subjects & lower attendance |
| **Weak Subjects Triggered (<50%)** | `24 students` | Physics & Higher Math (<50%) for Tier 3 & Tier 4 |

---

*Generated automatically from `db.sqlite3` evaluation verification.*