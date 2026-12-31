# Series continuity
`production/series.json` holds the worlds, cast colours, narrator and notice. The gate compares every episode with it.

1. **One world is one run.** The main world is run `eaa37ae7-1815-4443-91d0-c501b6c3867a` ("island-one"). Facts of several runs are never told as one history; an episode of several runs names the world in every scene (ADR 0015).
2. **Other worlds** need their own entry. A run that starts like the main world and follows another rule has the role "experiment", with `branch_of` and `changed`: it is a comparison and never becomes history of the series. Any other world (another seed or scenario) has the role "other". The brief needs `other_world_notice`: what viewers are told, in narration or on screen.
3. **Same across episodes of one world:** map, resident IDs, positions, possessions, relations and dates. They come from the same database, so they are read, never remembered or retyped.
4. **Same across the series:** colours of known residents, typeface, HUD, notice, narrator. A new focal resident gets a fixed colour in the episode manifest and, with the approved episode, in series.json. The drawing code reads them there.
5. **A figure over several runs** says so ("in twelve runs"), and is not presented as history of the main world.
6. **After day 30** the main world has no events. A later episode can go back in time or use another world; it cannot invent what came next.
