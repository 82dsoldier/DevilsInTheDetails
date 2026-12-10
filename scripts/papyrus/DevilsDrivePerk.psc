Scriptname DevilsDrivePerk extends Perk Hidden Const
{The "Recruit" button on ordinary people (the recruiting drive): the perk's conditions choose who shows
it, and DevilsDrive decides.}

DevilsDrive Property Drive Auto Const Mandatory

Function Fragment_Entry_00(ObjectReference akTargetRef, Actor akActor)
	Drive.Ask(akTargetRef as Actor)
EndFunction
