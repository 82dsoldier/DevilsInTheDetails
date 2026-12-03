Scriptname DevilsBreachPatch extends ObjectReference
{The construction barrier in the breach in Hanscom's south fence ("Mending Fences"): once the raid's
over, using it patches the fence with 10 junk items (the author, 2026-11-24: "anything marked
junk"). The junk walls across the gap come on, the barrier goes, and the Devils count it (trust
task 3).

Junk is every scrappable misc item in Fallout4.esm, in lists of about 25, so counting and taking
it is a few calls per list rather than one per item.}

Quest Property MyQuest Auto Const Mandatory
{DevilsBreach, "Mending Fences".}
DevilsTrust Property Trust Auto Const Mandatory
FormList[] Property JunkLists Auto Const Mandatory
ObjectReference[] Property Walls Auto Const Mandatory
{The junk walls across the gap, initially disabled.}
int Property JunkNeeded = 10 Auto Const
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
	int have = 0
	int i = 0
	While i < JunkLists.Length
		have += player.GetItemCount(JunkLists[i])
		i += 1
	EndWhile
	If have < JunkNeeded
		Debug.Notification("Patching the fence takes " + JunkNeeded + " junk items. You have " + have + ".")
		busy = false
		Return
	EndIf
	int left = JunkNeeded
	i = 0
	While i < JunkLists.Length && left > 0
		FormList list = JunkLists[i]
		If player.GetItemCount(list) > 0
			int j = 0
			While j < list.GetSize() && left > 0
				Form item = list.GetAt(j)
				int n = player.GetItemCount(item)
				If n > 0
					If n > left
						n = left
					EndIf
					player.RemoveItem(item, n, true)
					left -= n
				EndIf
				j += 1
			EndWhile
		EndIf
		i += 1
	EndWhile
	Patch()
EndEvent

Function Patch()
	Debug.Notification("You patch the fence with " + JunkNeeded + " pieces of junk.")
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
