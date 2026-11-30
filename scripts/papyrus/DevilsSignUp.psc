Scriptname DevilsSignUp extends TopicInfo Const
{On SSG Brannock's sign-up lines (officer or enlisted): when the line ends, Nate is signed up.
Records which (DevilsNateRank: 1 officer, 2 enlisted, a corporal), sets the quest's stage
(its log entry), and shows the objective that says what's next, so the player sees the story
move on (the author, 2026-11-24).}

Quest Property MyQuest Auto Const Mandatory
{The quest: DevilsRecruiting ("All the Way").}

GlobalVariable Property Rank Auto Const Mandatory
{DevilsNateRank.}

float Property RankValue Auto Const Mandatory
{1 for an officer, 2 for enlisted.}

int Property StageToSet = 10 Auto Const
{Signed up.}

int Property ObjectiveToShow = 10 Auto Const
{Report to jump school.}

int Property XP = 75 Auto Const
{Experience for finishing the task (the author, 2026-11-30: "we should be giving points for
finishing tasks"), as vanilla's XPRadiant (75), given once.}

Event OnEnd(ObjectReference akSpeakerRef, bool abHasBeenSaid)
	Debug.Trace(self + " signing up: rank " + RankValue + ", stage " + StageToSet)
	Rank.SetValue(RankValue)
	If !MyQuest.GetStageDone(StageToSet)
		Game.RewardPlayerXP(XP)
	EndIf
	MyQuest.SetStage(StageToSet)
	MyQuest.SetObjectiveDisplayed(ObjectiveToShow)
EndEvent
