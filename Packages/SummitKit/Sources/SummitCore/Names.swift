import Foundation

/// Names for sketched mountains (port of `extension/lib/names.js`). Seeded, so a
/// seed always gives the same name in the app and the extension. Every name is
/// built from real words of a mountain-naming tradition that suits the shape and
/// landscape (English, French, Italian, German, Spanish).
public enum MountainNames {
    private static let enAdj = ["Grey", "Silver", "Lantern", "Raven", "Cinder", "Copper", "Lonely", "Morning", "Evening", "Sentinel",
        "Hawk", "Cloud", "Pilgrim", "Hollow", "Bright", "Quiet", "Storm", "Ember", "Juniper", "Larch", "Falcon", "Heron"]
    private static let enSurname = ["Hollis", "Ashby", "Calder", "Merritt", "Whitlock", "Harlan", "Pemberton", "Avery", "Sinclair",
        "Thorne", "Fairweather", "Kestrel", "Lowell", "Marlow", "Ridley", "Tamsin", "Wren", "Ellery"]
    private static let enForm: [String: [String]] = [
        "horn": ["Spire", "Tooth", "Needle", "Horn", "Fang", "Pinnacle"],
        "cone": ["Cone", "Dome", "Crater", "Butte"],
        "ridge": ["Ridge", "Crest", "Range", "Massif", "Peak"],
        "mesa": ["Table", "Mesa", "Butte", "Bench", "Tableland"],
    ]
    private static let fr: [String: [String]] = [
        "horn": ["Aiguille", "Dent", "Pic", "Bec"],
        "cone": ["Puy", "Mont", "Pic"],
        "ridge": ["Mont", "Crête", "Grande Arête"],
        "mesa": ["Plateau", "Table"],
    ]
    private static let frOf = ["du Corbeau", "du Loup", "de l'Aube", "des Brumes", "du Givre", "de l'Étoile", "du Chamois", "des Glaciers",
        "du Vent", "de la Lune", "des Aigles", "du Silence", "Rouge", "Blanche", "Noire"]
    private static let it: [String: [String]] = [
        "horn": ["Punta", "Cima", "Torre", "Campanile"],
        "cone": ["Monte", "Cono", "Vulcano"],
        "ridge": ["Monte", "Cresta", "Cima"],
        "mesa": ["Altopiano", "Pala"],
    ]
    private static let itOf = ["del Lupo", "dell'Alba", "delle Nebbie", "del Vento", "della Luna", "del Falco", "delle Stelle", "Bianca",
        "Rossa", "Grigia", "del Silenzio", "del Camoscio"]
    private static let deFirst = ["Raben", "Nebel", "Wolfs", "Adler", "Stern", "Morgen", "Abend", "Silber", "Eis", "Wind", "Gems", "Mond"]
    private static let deForm: [String: [String]] = [
        "horn": ["horn", "spitze", "zahn", "nadel"],
        "cone": ["kopf", "kuppe", "berg"],
        "ridge": ["grat", "kamm", "berg", "stock"],
        "mesa": ["platte", "tafel"],
    ]
    private static let es: [String: [String]] = [
        "horn": ["Cerro", "Aguja", "Picacho"],
        "cone": ["Volcán", "Cerro", "Nevado"],
        "ridge": ["Cerro", "Nevado", "Cordón"],
        "mesa": ["Mesa", "Meseta"],
    ]
    private static let esOf = ["del Cóndor", "Lucero", "Ceniza", "de la Aurora", "del Viento", "de las Nubes", "Blanco", "Colorado",
        "del Puma", "de la Luna", "Escondido", "de las Estrellas"]
    private static let traditions: [String: [String]] = [
        "alpine": ["fr", "it", "de", "en"], "glacier": ["fr", "de", "en", "es"], "conifer": ["en", "en", "de"],
        "granite": ["en", "en", "fr"], "savanna": ["en"], "fynbos": ["en"], "desert": ["en", "es"], "rainforest": ["en", "es"],
        "volcanic": ["es", "it", "en"], "polar": ["en"], "temperate": ["en", "de", "it"], "highland": ["en"],
    ]

    /// A plausible, fictional mountain name for `seed`. Unknown shapes count as
    /// "ridge"; unknown landscapes use English names.
    public static func name(seed: Double, shape: String? = nil, biome: String? = nil) -> String {
        var r = SeededRandom(seed: "name:" + JS.string(seed))
        let shape = shape.flatMap { enForm[$0] != nil ? $0 : nil } ?? "ridge"
        let tradition = r.pick(biome.flatMap { traditions[$0] } ?? ["en"])
        switch tradition {
        case "fr":
            let of = r.pick(frOf)
            let head = r.pick(fr[shape]!)
            let fem = ["Aiguille", "Dent", "Crête", "Grande Arête", "Table"].contains(head)
            if ["Rouge", "Blanche", "Noire"].contains(of), !fem { return head + " " + r.pick(["du Corbeau", "des Brumes", "de l'Aube"]) }
            return head + " " + of
        case "it":
            let head = r.pick(it[shape]!)
            let of = r.pick(itOf)
            let fem = ["Punta", "Cima", "Torre", "Cresta", "Pala"].contains(head)
            if ["Bianca", "Rossa", "Grigia"].contains(of) { return head + " " + (fem ? of : String(of.dropLast()) + "o") }
            return head + " " + of
        case "de":
            let w = r.pick(deFirst) + r.pick(deForm[shape]!)
            return String(w.prefix(1)) + w.dropFirst().lowercased()
        case "es":
            let head = r.pick(es[shape]!)
            var of = r.pick(esOf)
            let fem = ["Aguja", "Mesa", "Meseta"].contains(head)
            if fem, ["Blanco", "Colorado", "Escondido"].contains(of) { of = String(of.dropLast()) + "a" }
            return head + " " + of
        default:
            let form = r.pick(enForm[shape] ?? enForm["ridge"]!)
            let style = r.next()
            if style < 0.42 { return "Mount " + r.pick(enSurname) }
            if style < 0.84 { return r.pick(enAdj) + " " + form }
            return "The " + form
        }
    }
}
