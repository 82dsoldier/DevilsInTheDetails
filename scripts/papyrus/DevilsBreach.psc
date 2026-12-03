Scriptname DevilsBreach extends Quest
{"Mending Fences" (the author, 2026-12-03): the breach in Hanscom's south fence, below the DRMO.
Brannock asks Nate to fix it: yes is stage 10, no is stage 5 (he doesn't ask again, and coming
to the breach anyway starts the quest there). The first time after either that Nate comes near the
breach, raiders come through it; when they're all dead the raid's over (stage 20) and the fence
can be patched with junk at the construction barrier (DevilsBreachPatch, stage 30).

One raid only, for now: recurring raids come with the systemic life (DESIGN.md).}

ObjectReference Property Barrier Auto Const Mandatory
{The construction barrier in the gap: the raid starts when Nate comes this close to it.}
ObjectReference[] Property SpawnMarkers Auto Const Mandatory
{Where the raiders come in, in the gap, facing into the base: one raider each.}
ActorBase[] Property Raiders Auto Const Mandatory
{Leveled raiders, one per marker (the list repeats if shorter).}
float Property RaidDistance = 3000.0 Auto Const
{About 43 m: close enough to see the gap, far enough to meet them in it.}
int Property StageDeclined = 5 Auto Const
{Nate told Brannock "Not my problem.": no quest yet, but the raid still waits at the breach.}
int Property StageTold = 10 Auto Const
int Property StageRaidOver = 20 Auto Const
int Property ObjectiveCheck = 10 Auto Const
int Property ObjectivePatch = 20 Auto Const

bool raided = false
int alive = 0

Event OnStageSet(int auiStageID, int auiItemID)
	If (auiStageID == StageTold || auiStageID == StageDeclined) && !raided && !GetStageDone(StageRaidOver)
		RegisterForDistanceLessThanEvent(Game.GetPlayer(), Barrier, RaidDistance)
	EndIf
EndEvent

Event OnDistanceLessThan(ObjectReference akObj1, ObjectReference akObj2, float afDistance)
	If raided || GetStageDone(StageRaidOver)
		Return
	EndIf
	raided = true
	UnregisterForDistanceEvents(akObj1, akObj2)
	If !GetStageDone(StageTold)
		; He said no to Brannock, and came anyway: the quest starts here.
		SetStage(StageTold)
		SetObjectiveDisplayed(ObjectiveCheck)
	EndIf
	Actor player = Game.GetPlayer()
	int i = 0
	While i < SpawnMarkers.Length
		Actor a = SpawnMarkers[i].PlaceActorAtMe(Raiders[i % Raiders.Length])
		If a
			RegisterForRemoteEvent(a, "OnDeath")
			a.StartCombat(player)
			alive += 1
		EndIf
		i += 1
	EndWhile
	Debug.Trace("DevilsBreach: " + alive + " raiders through the fence")
	Debug.Notification("Raiders, coming through the fence!")
	If alive == 0
		RaidOver()
	EndIf
EndEvent

Event Actor.OnDeath(Actor akSender, Actor akKiller)
	UnregisterForRemoteEvent(akSender, "OnDeath")
	alive -= 1
	If alive <= 0
		RaidOver()
	EndIf
EndEvent

Function RaidOver()
	If GetStageDone(StageRaidOver)
		Return
	EndIf
	SetStage(StageRaidOver)
	SetObjectiveCompleted(ObjectiveCheck)
	SetObjectiveDisplayed(ObjectivePatch)
EndFunction
