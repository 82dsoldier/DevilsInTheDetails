Scriptname DevilsBreachPatch extends ObjectReference
{The construction barrier in the breach in Hanscom's south fence ("Mending Fences"): once the raid's
over, using it patches the fence with 5 wood, 5 steel and 2 rubber (the author, 2026-12-03; first
10 junk items). Counted and taken as a workbench does: scrap, or junk broken down for it, the
leftovers given back. The junk walls across the gap come on, the barrier goes, and the Devils
count it (trust task 3).}

Quest Property MyQuest Auto Const Mandatory
{DevilsBreach, "Mending Fences".}
DevilsTrust Property Trust Auto Const Mandatory
Component Property Wood Auto Const Mandatory
Component Property Steel Auto Const Mandatory
Component Property Rubber Auto Const Mandatory
int Property WoodNeeded = 5 Auto Const
int Property SteelNeeded = 5 Auto Const
int Property RubberNeeded = 2 Auto Const
ObjectReference[] Property Walls Auto Const Mandatory
{The junk walls across the gap, initially disabled.}
int Property StageTold = 10 Auto Const
int Property StageRaidOver = 20 Auto Const
int Property StagePatched = 30 Auto Const
int Property ObjectivePatch = 20 Auto Const
int Property XP = 75 Auto Const
{As the other tasks: vanilla's XPRadiant.}

bool busy = false

Event OnActivate(ObjectReference akActionRef)
	Actor player = Game.GetPlayer()
	If akActionRef != player || busy || MyQuest.GetStageDone(StagePatched)
		Return
	EndIf
	If !MyQuest.GetStageDone(StageRaidOver)
		If MyQuest.GetStageDone(StageTold)
			Debug.Notification("Not while there are raiders coming through it.")
		Else
			Debug.Notification("Somebody ought to fix this fence.")
		EndIf
		Return
	EndIf
	busy = true
	int haveWood = player.GetComponentCount(Wood)
	int haveSteel = player.GetComponentCount(Steel)
	int haveRubber = player.GetComponentCount(Rubber)
	If haveWood < WoodNeeded || haveSteel < SteelNeeded || haveRubber < RubberNeeded
		Debug.Notification("Patching the fence takes " + WoodNeeded + " wood, " + SteelNeeded + " steel and " + RubberNeeded + " rubber. You have " + haveWood + ", " + haveSteel + " and " + haveRubber + ".")
		busy = false
		Return
	EndIf
	player.RemoveComponents(Wood, WoodNeeded)
	player.RemoveComponents(Steel, SteelNeeded)
	player.RemoveComponents(Rubber, RubberNeeded)
	Patch()
EndEvent

Function Patch()
	Debug.Notification("You patch the fence.")
	int i = 0
	While i < Walls.Length
		Walls[i].EnableNoWait(true)
		i += 1
	EndWhile
	MyQuest.SetStage(StagePatched)
	MyQuest.SetObjectiveCompleted(ObjectivePatch)
	Game.RewardPlayerXP(XP)
	Utility.Wait(2.0)
	Trust.Earn(3, "The Devils noticed.")
	DisableNoWait(true)
EndFunction
