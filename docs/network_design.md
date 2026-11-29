# Network Design


Our Network is divided into multiple levels. These levels help us identify how the network works and what are the factors for students to achieve better results for their courses. 

The network has 14 conceptual variables and 2 variables are for planning the which are the predicted scores. When instantiated for multiple subjects and topics, the actual graph will contain more nodes.

### Variable Inventory
| Level | Variables |
| --- | --- |
| Student| StudyConsistency, SleepQuality, CurrentStress, AvailableStudyTime |
| Subject | DaysToExam, SubjectDifficulty, SubjectReadiness, ExamSuccess, CrammingRisk |
| Topic | TopicDifficulty, CurrentMastery, StudyAction, FutureMastery |
| Daily Planning|  PlannedWorkload, PredictedStress |

### Final Directed Edges

| Parent | Child |
| --- | --- |
| CurrentMastery	| FutureMastery | 
|TopicDifficulty |	FutureMastery |
|StudyConsistency	| FutureMastery|
|SleepQuality	| FutureMastery|
|StudyAction	| FutureMastery|
|FutureMastery (all topics) |	SubjectReadiness|
|DaysToExam |	SubjectReadiness|
|SubjectDifficulty |	SubjectReadiness|
|SubjectReadiness	| ExamSuccess|
|DaysToExam	| CrammingRisk|
|SubjectReadiness |	CrammingRisk|
|StudyConsistency	| CrammingRisk|
|CurrentStress	| PredictedStress|
|SleepQuality	| PredictedStress|
|AvailableStudyTime |	PredictedStress|
|PlannedWorkload	| PredictedStress|

### Bayesian Network

``` mermaid
graph TD;
CurrentMastery-->FutureMastery;
TopicDifficulty-->FutureMastery;
StudyConsistency-->FutureMastery;
SleepQuality-->FutureMastery;
StudyAction-->FutureMastery;
FutureMastery-->SubjectReadiness;
DaysToExam-->SubjectReadiness;
SubjectDifficulty-->SubjectReadiness;
SubjectReadiness-->ExamSuccess;
DaysToExam-->CrammingRisk;
SubjectReadiness-->CrammingRisk;
StudyConsistency-->CrammingRisk;
CurrentStress-->PredictedStress;
SleepQuality-->PredictedStress;
AvailableStudyTime-->PredictedStress;
PlannedWorkload-->PredictedStress;


```
