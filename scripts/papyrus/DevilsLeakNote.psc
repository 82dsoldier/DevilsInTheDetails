Scriptname DevilsLeakNote extends ObjectReference
{Tom Kessler's caravan schedule, in his footlocker ("The Leak"): taking it, or reading it, is a clue
(stage 30). Before Brannock's asked, it counts when he does (DevilsLeak).}

Quest Property Leak Auto Const Mandatory
int Property StageStarted = 10 Auto Const
int Property StageSchedule = 30 Auto Const

Event OnContainerChanged(ObjectReference akNewContainer, ObjectReference akOldContainer)
	If akNewContainer == Game.GetPlayer()
		Found()
	EndIf
EndEvent

Event OnRead()
	Found()
EndEvent

Function Found()
	If Leak.GetStageDone(StageStarted) && !Leak.GetStageDone(StageSchedule)
		Leak.SetStage(StageSchedule)
	EndIf
EndFunction
