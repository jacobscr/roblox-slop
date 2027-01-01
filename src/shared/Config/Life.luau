--!strict
-- Who may live in the landing sites. Off = the controller builds nothing and connects nothing per frame.
-- Aliens that can be caught do not run around (docs/KONZEPT.md, section 12): one sees them at a catch spot, as companion,
-- in the book and as the rare single sighting. Butterflies, birds, fish and critters are not affected.

return table.freeze({
	wildAliens = false, -- WildlifeController and its WildZones
	alienScenes = false, -- SceneController: small plays with aliens
})
