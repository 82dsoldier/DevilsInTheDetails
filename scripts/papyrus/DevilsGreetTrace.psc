Scriptname DevilsGreetTrace extends TopicInfo Const
{A diagnostic (2026-11-30): Brannock and Sergeant Airborne start their conversations as the player
walks up, without his pressing E, even from a save that never met them. On each of their
greetings this logs when it begins and ends, who says it, how far off the player is, and whether
the dialogue menu is open, to see how the conversation starts. Remove once that's found.}

Event OnBegin(ObjectReference akSpeakerRef, bool abHasBeenSaid)
	Log("begins", akSpeakerRef, abHasBeenSaid)
EndEvent

Event OnEnd(ObjectReference akSpeakerRef, bool abHasBeenSaid)
	Log("ends", akSpeakerRef, abHasBeenSaid)
EndEvent

Function Log(string what, ObjectReference speaker, bool said)
	Actor player = Game.GetPlayer()
	float d = -1.0
	If speaker
		d = speaker.GetDistance(player)
	EndIf
	Debug.Trace("DevilsGreetTrace " + Utility.GetCurrentRealTime() + ": greeting " + self + " " + what + ", said by " + speaker + " (said before: " + said + "), player " + d + " away, dialogue menu open: " + UI.IsMenuOpen("DialogueMenu") + ", player in a scene: " + player.GetCurrentScene())
EndFunction
