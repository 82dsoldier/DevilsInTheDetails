Scriptname DevilsLeakLocker extends ObjectReference
{Tom Kessler's footlocker ("The Leak"): taking the raider's flare from it is the same clue as taking
his caravan schedule (stage 30; the author took the flare for evidence, 2026-12-10). The flare is
vanilla ammo, which can't have a script, so the footlocker watches. Taken before Brannock's asked, it
counts when he does (DevilsLeak).}

Quest Property Leak Auto Const Mandatory
Ammo Property Flare Auto Const Mandatory
int Property StageStarted = 10 Auto Const
int Property StageSchedule = 30 Auto Const

Event OnInit()
	Watch()
EndEvent

Event OnLoad()
	Watch()
EndEvent

Event OnItemRemoved(Form akBaseItem, int aiItemCount, ObjectReference akItemReference, ObjectReference akDestContainer)
	If akBaseItem == Flare && akDestContainer == Game.GetPlayer()
		Found()
	EndIf
EndEvent

Function Watch()
	RemoveAllInventoryEventFilters()
	AddInventoryEventFilter(Flare)
	; A save from before this script, with the flare already taken.
	If GetItemCount(Flare) == 0 && Game.GetPlayer().GetItemCount(Flare) > 0
		Found()
	EndIf
EndFunction

Function Found()
	If Leak.GetStageDone(StageStarted) && !Leak.GetStageDone(StageSchedule)
		Leak.SetStage(StageSchedule)
	EndIf
EndFunction
