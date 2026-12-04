Scriptname DevilsLeak extends Quest
{"The Leak" (the author, 2026-12-04): somebody in Brannock's recruiting line is a raider scout,
counting the caravans to the DRMO. Brannock asks Nate to find him: yes is stage 10, no is stage 5
(he asks again). The clues are stages; any two are proof, and Brannock takes an accusation only
with proof:
  20  Kessler's story: he knows the caravan days (his answer to "Why join the Devils?")
  30  Kessler's caravan schedule, from his footlocker (DevilsLeakNote)
  40  the note at the dead drop (part two: the night walks)
Accusing him with proof is stage 50; handing him over, 60, completes it (trust task 2), and he's
gone once Nate isn't looking.}

GlobalVariable Property Proof Auto Const Mandatory
{DevilsLeakProof: how many clues Nate has. Brannock's dialogue checks it.}
int Property ProofNeeded = 2 Auto Const
DevilsTrust Property Trust Auto Const Mandatory
Book Property Schedule Auto Const Mandatory
{Kessler's caravan schedule: picked up before the quest started, it counts when it starts.}
ReferenceAlias Property Scout Auto Const Mandatory
{Tom Kessler.}
int Property StageDeclined = 5 Auto Const
int Property StageStarted = 10 Auto Const
int Property StageStory = 20 Auto Const
int Property StageSchedule = 30 Auto Const
int Property StageDrop = 40 Auto Const
int Property StageAccused = 50 Auto Const
int Property StageHandedOver = 60 Auto Const
int Property ObjectiveFind = 10 Auto Const
int Property ObjectiveTell = 20 Auto Const
float Property GoneDistance = 4000.0 Auto Const
{He goes once Nate is this far off, or can't see him.}

Event OnStageSet(int auiStageID, int auiItemID)
	If auiStageID == StageStarted
		If Game.GetPlayer().GetItemCount(Schedule) > 0
			SetStage(StageSchedule)
		EndIf
	ElseIf auiStageID == StageStory
		Clue("Kessler knows the caravan days. How would a farmhand know that?")
	ElseIf auiStageID == StageSchedule
		Clue("A caravan schedule, in Kessler's hand.")
	ElseIf auiStageID == StageDrop
		Clue("Kessler's note at the drop: the next caravan.")
	ElseIf auiStageID == StageHandedOver
		SetObjectiveCompleted(ObjectiveTell)
		Utility.Wait(2.0)
		Trust.Earn(2, "The Devils noticed.")
		StartTimer(5.0)
	EndIf
EndEvent

Function Clue(string news)
	If !GetStageDone(StageStarted)
		Return
	EndIf
	Proof.Mod(1)
	Debug.Notification(news)
	Debug.Trace("DevilsLeak: clue, " + Proof.GetValueInt() + " of " + ProofNeeded)
	If Proof.GetValueInt() >= ProofNeeded && !IsObjectiveDisplayed(ObjectiveTell)
		SetObjectiveCompleted(ObjectiveFind)
		SetObjectiveDisplayed(ObjectiveTell)
	EndIf
EndFunction

Event OnTimer(int aiTimerID)
	; Kessler goes off-screen: nobody says how.
	Actor tom = Scout.GetActorRef()
	If !tom || tom.IsDisabled()
		Return
	EndIf
	Actor player = Game.GetPlayer()
	If !tom.Is3DLoaded() || player.GetDistance(tom) > GoneDistance || !player.HasDetectionLOS(tom)
		tom.Disable()
		Debug.Trace("DevilsLeak: Kessler's gone")
	Else
		StartTimer(5.0)
	EndIf
EndEvent
