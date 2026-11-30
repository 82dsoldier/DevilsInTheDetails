Scriptname DevilsTopicStage extends TopicInfo Const
{On a line: when it ends, set the quest's stage, and complete one objective and show the next,
so the player sees the story move on. First used on Sergeant Airborne's first greeting
(2026-11-27): Nate has reported to jump school, and the mock door is next.}

Quest Property MyQuest Auto Const Mandatory
{The quest: DevilsRecruiting ("All the Way").}

int Property StageToSet Auto Const Mandatory

int Property ObjectiveToComplete = -1 Auto Const
{-1 for none.}

int Property ObjectiveToShow = -1 Auto Const
{-1 for none.}

int Property XP = 75 Auto Const
{Experience for finishing the task (the author, 2026-11-30: "we should be giving points for
finishing tasks"), as vanilla's XPRadiant (75), given once.}

ReferenceAlias Property MarkAlias Auto Const
ObjectReference Property MarkRef Auto Const
{The shown objective's target, put in its alias (MarkAlias): in a save from before the alias was
added, it's empty and the objective has no marker.}

Event OnEnd(ObjectReference akSpeakerRef, bool abHasBeenSaid)
	If MyQuest.GetStageDone(StageToSet)
		Return
	EndIf
	MyQuest.SetStage(StageToSet)
	Game.RewardPlayerXP(XP)
	If ObjectiveToComplete >= 0
		MyQuest.SetObjectiveCompleted(ObjectiveToComplete)
	EndIf
	If ObjectiveToShow >= 0
		MyQuest.SetObjectiveDisplayed(ObjectiveToShow)
		If MarkAlias && MarkRef
			MarkAlias.ForceRefTo(MarkRef)
		EndIf
	EndIf
EndEvent
