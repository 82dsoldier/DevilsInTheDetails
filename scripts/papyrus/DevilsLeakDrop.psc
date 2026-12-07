Scriptname DevilsLeakDrop extends Actor
{Tom Kessler's night walk ("The Leak"): at 02:00 he slips out of his cot to the mailbox in the alley
by the derelict past the jump school, his dead drop. Once Brannock's asked Nate to find the scout,
the first time he gets there he leaves a note naming the next caravan; taking it, or reading it, is
the third clue (stage 40, DevilsLeakNote). Follow him, or look after.}

Package Property DropPackage Auto Const Mandatory
ObjectReference Property Mailbox Auto Const Mandatory
Book Property DropNote Auto Const Mandatory
Quest Property Leak Auto Const Mandatory
int Property StageStarted = 10 Auto Const
int Property StageDrop = 40 Auto Const
float Property Reach = 300.0 Auto Const
{He's at the drop this close to the mailbox.}

Event OnPackageStart(Package akNewPackage)
	If akNewPackage == DropPackage
		Debug.Trace("DevilsLeakDrop: Kessler's off to the drop")
		StartTimer(3.0)
	EndIf
EndEvent

Event OnTimer(int aiTimerID)
	If GetCurrentPackage() != DropPackage
		Return
	EndIf
	If GetDistance(Mailbox) > Reach
		StartTimer(3.0)
		Return
	EndIf
	If Leak.GetStageDone(StageStarted) && !Leak.GetStageDone(StageDrop) && Mailbox.GetItemCount(DropNote) == 0 && Game.GetPlayer().GetItemCount(DropNote) == 0
		Mailbox.AddItem(DropNote)
		Debug.Trace("DevilsLeakDrop: the note's in the mailbox")
	EndIf
EndEvent
