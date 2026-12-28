"""Matterhorn detail inks for kit_photos (g-details-b): noon (sun from the left) and a designed moonlit night
(moon from the right). Values sampled/simplified from the Riffelsee and Findeln photographs."""

KIT = {
    "noon": dict(
        larch=dict(lit="#bcc45c", mid="#8d9c40", shade="#4f6a3c", trunk="#7a4a30"),
        pine=dict(lit="#76904a", mid="#46683c", shade="#22403a", trunk="#5a3a2a"),
        rock=dict(lit="#c9c9b9", mid="#9aa09a", shade="#687284", deep="#333c3a", lichen="#b0b67c"),
        scree=dict(lit="#b4ada0", shade="#6e6c78"),
        tuft=("#8f9a44", "#4a5828"),
        cotton=dict(leaf="#7f8a3a", leaf2="#46542a", stem="#c2b27e", head="#fdfaf2", head2="#c6cede"),
        house=dict(wall="#f2ece0", wall2="#b6b6c6", wood="#76492e", wood2="#3e2c2c", wood3="#291e20", frame="#efe6d2",
                   glass="#2a2430", balcony="#8a5c3a", eave_sh="#2a2230", roof="#bdb7ae", roof2="#807c88", roof3="#5e5a68",
                   roof_edge="#4a4652", stone="#aaa69c", stone2="#77757f", deep="#231d24", ground_sh="#3a4422",
                   ochre="#c89a58", door="#4a3020", lamp="#ffd27a"),
        chapel_eave="#a9a7ba",
        crag=dict(lit="#4e5646", mid="#3a4a40", shade="#1c2630", deep="#121a1e", bed="#5e6654", lichen="#8a9672",
                  rust="#6e4c36", turf="#56602e"),
        turf_tex="#7f8a42", turf_tex2="#455228", path="#b6a47e", path_edge="#7c6c50",
        flowers=("#2f4fd0", "#f2cc34", "#d4507c", "#fdfaf2"),
    ),
    "night": dict(
        larch=dict(lit="#4a5690", mid="#2c3466", shade="#161a42", trunk="#1a1838"),
        pine=dict(lit="#3a4680", mid="#202858", shade="#10143a", trunk="#141634"),
        rock=dict(lit="#6a72b0", mid="#3c427c", shade="#22265a", deep="#0e1030", lichen="#545e98"),
        scree=dict(lit="#5a62a0", shade="#262a5e"),
        tuft=("#2c3470", "#161a42"),
        cotton=dict(leaf="#232a5e", leaf2="#14183e", stem="#4a4a80", head="#b9bdea", head2="#7a80c0"),
        house=dict(wall="#7a80bc", wall2="#363a74", wood="#2c2850", wood2="#1a1636", wood3="#100e26", frame="#4e5288",
                   glass="#0c0c24", balcony="#3a3256", eave_sh="#0e0c24", roof="#7a7eb8", roof2="#3e4280", roof3="#2a2c5e",
                   roof_edge="#1c1e4a", stone="#50548c", stone2="#2c2e64", deep="#0b0c26", ground_sh="#0b0c26",
                   ochre="#4c4672", door="#1a1430", lamp="#ffcf6a"),
        chapel_eave="#2a2c60",
        crag=dict(lit="#262c5a", mid="#181c40", shade="#0e1030", deep="#090a22", bed="#323a72", lichen="#2a3062",
                  rust="#201c3e", turf="#1a1e46"),
        turf_tex="#21275c", turf_tex2="#0e1030", path="#3e4278", path_edge="#1a1c44",
        flowers=("#4a4e98", "#8a86b8", "#6a5a9a", "#b9bdea"),
    ),
}
KIT["dawn"] = KIT["noon"]
