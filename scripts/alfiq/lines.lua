-- Speaker, spoken line, exit, optional action. Rebuild Alfiq.esp after editing.
local lines = {
    captive = {"Dra'Vashai", "An Alfiq, so far from Elsweyr? Softly, friend. These walls have ears. On the crates at the back of the cave, there is a key. Bring it to this one, yes?", "Miri will find it."},
    key = {"Dra'Vashai", "Ah, that is the key. Quick now, before they see.", "Not yet.", "Unlock the bracers."},
    others = {"Dra'Vashai", "Now the others, please. Baadargo, Okaw and Banalz, in the cell down the passage. When all are free, we deal with the guards. Not before.", "This one will see them free."},
    baadargo = {"Baadargo", "Dra'Vashai sends you? Then the moons smile on Baadargo today. Here, the lock is on this side.", "Wait a moment.", "Unlock the bracers."},
    bound = {"Okaw / Banalz", "At the sight of the key, the prisoner kneels and holds out a shackled wrist.", "Step back.", "Unlock the bracers."},
    ready = {"Freed prisoner", "The prisoner waits in silence, watching the passage.", "Step away."},
    noKey = {"Prisoner", "The bracers are locked. Miri needs the key.", "Step back."},
    freed = {"Prisoner", "The lock clicks open. The prisoner slips off the bracers.", "Step away."},
    fetching = {"Dra'Vashai", "Thank you for freeing us, Alfiq. This one must fetch his boots. Much more than warm feet in those boots.", "Goodbye"},
    bootsFound = {"Dra'Vashai", "Thank you for freeing us, Alfiq! May I have my boots? Too big for your paws.", "Not yet.", "Give Dra'Vashai his boots."},
    tradehouse = {"Dra'Vashai", "Still there! Two green stones, sewn into the lining. A good friend did the stitching. Will you take this one to Arrille's Tradehouse in Seyda Neen? One stone should buy a decent shirt.", "Not just yet.", "Come. Miri knows the way."},
    toShop = {"Dra'Vashai", "Lead on, friend. Dra'Vashai would rather not go into town dressed like this, but where else can he buy a shirt?", "Goodbye"},
    shopping = {"Dra'Vashai", "Arrille has a fine shirt. A very fine price, too. Give this one two hours to talk him down, yes?", "Goodbye"},
    escort = {"Dra'Vashai", "A good fit, no? In Old Ebonheart there is a Mission of our people. They will know of ships to Elsweyr. Shall we walk to Ebonheart first? From there we can see the mainland across the water.", "Wait here.", "We go together, then."},
    waitHere = {"Dra'Vashai", "Very well. This one will wait here.", "Goodbye"},
    onward = {"Dra'Vashai", "To Ebonheart, then. Keep an eye out for the ships, Miri.", "Goodbye"},
    passage = {"Dra'Vashai", "There, across the water. Old Ebonheart. Domiah sails there from these docks. If you can find ten drakes, this one will speak to her. She need only hear one of us ask for passage.", "Miri will look for the gold.", "Give Dra'Vashai ten drakes."},
    shortFare = {"Dra'Vashai", "Ten drakes for the crossing. Lead this one to Domiah when you have them. Or perhaps Miri would rather walk on air?", "Miri will see what she can find."},
    fareReady = {"Dra'Vashai", "Ten drakes. Good. Lead the way to Domiah at the docks. When you find her, leave the talking to this one.", "Come along."},
    board = {"Domiah", "Old Ebonheart? Ten drakes, Khajiit. And if that cat's yours, keep her out of the fish barrels.", "Purr... (Stay ashore.)", "Let Dra'Vashai pay and sail."},
    sailing = {"Domiah", "Ten drakes. All aboard! Next stop, Old Ebonheart.", "Goodbye"},
    dreamer1 = {"Dreamer", "Lord Dagoth shall drive the foreigners from this land and restore the ancient glories of the Dunmer. But you... perhaps you may stay, kitten.", "Purr..."},
    dreamer2 = {"Dreamer", "We have you in our discerning eye, little one. We see you, waking and sleeping. Mostly sleeping.", "Purr..."},
    dreamer3 = {"Dreamer", "Do you dream, little one? Does He speak to you also?", "Purr..."},
    dreamer4 = {"Dreamer", "The Sixth House is risen, and Dagoth is its glory. Come, little one. There are rats in the halls of our fathers.", "Purr..."},
    dreamer5 = {"Dreamer", "I had a little cat like you once. Before the dreams... Before... The Sixth House is risen, and Dagoth is its glory.", "Purr..."},
    dreamer6 = {"Dreamer", "The outlanders shall be driven into the sea. But a cat knows no borders. A cat is no outlander.", "Purr..."},
    agning = {"Agning", "You've been eyeing that cake since you came in, little one. Two drakes for the whole thing.", "Purr...", "Nudge two drakes toward him."},
    poor = {"Agning", "That cake's two drakes, little one. Unless you've got a purse under all that fur?", "Purr..."},
    sold = {"Agning", "Did you just push two drakes across my counter? Well, a customer's a customer. Mind the icing, whiskers.", "Purr..."},
    guardRoll = {"Guard", "Oh, were you craving something sweet? Cute! Go on, keep it.", "Purr..."},
    guard = {"Guard", "What's that in your mouth? Oh, keep it, little rascal. Off you go.", "Purr..."},
    stray1 = {"Non-Khajiit", "Aren't you a cute kitty?", "Purr..."},
    stray2 = {"Non-Khajiit", "Where is your home, little one?", "Purr..."},
    stray3 = {"Non-Khajiit", "Shoo! I saw you eyeing that fish.", "Purr..."},
    stray4 = {"Non-Khajiit", "Lost your mother, have you?", "Purr..."},
    stray5 = {"Non-Khajiit", "Here, kitty. Goodness, you're all paws!", "Purr..."},
    stray6 = {"Non-Khajiit", "Did you come off that ship?", "Purr..."},
}

-- Only greetings selected by story.lua need a cue. Native replies and
-- the boots sequence are selected by Choice and journal conditions instead.
local cues = {
    captive = 1, key = 2, others = 3, baadargo = 4, bound = 5, ready = 6, noKey = 7,
    passage = 8, fareReady = 9, board = 10,
    agning = 14, poor = 15,
    guardRoll = 16, guard = 17,
    stray1 = 21, stray2 = 22, stray3 = 23, stray4 = 24, stray5 = 25, stray6 = 26,
    dreamer1 = 31, dreamer2 = 32, dreamer3 = 33, dreamer4 = 34, dreamer5 = 35, dreamer6 = 36,
}
for key, cue in pairs(cues) do lines[key].cue = cue end
return lines
