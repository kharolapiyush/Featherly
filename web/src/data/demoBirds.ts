/**
 * DEMO DATA - for UI development only.
 *
 * These six records are written as short, general descriptions of common
 * South Asian birds, so the layout can be reviewed with realistic text.
 * They are NOT the project's bird database and have not been checked
 * line by line against primary sources. The real records will come from
 * PostgreSQL (Phase 7), verified against sources such as the IUCN Red
 * List, eBird / Birds of the World and GBIF.
 *
 * No photos are included (we only use images we have a licence for);
 * the UI shows an illustrated placeholder instead.
 */
import type { BirdDetail } from "../types/bird";

const VERIFY: BirdDetail["sources"] = [
  { name: "Demo text: verify against the IUCN Red List", url: "https://www.iucnredlist.org" },
  { name: "Demo text: verify against eBird", url: "https://ebird.org" },
  { name: "Demo text: verify against GBIF", url: "https://www.gbif.org" },
];

export const DEMO_BIRDS: BirdDetail[] = [
  {
    id: 1,
    common_name: "Indian Peafowl",
    scientific_name: "Pavo cristatus",
    family: "Phasianidae",
    order: "Galliformes",
    native_names: [
      { name: "Mor", script_name: "मोर", language: "Hindi" },
      { name: "Mayil", script_name: "மயில்", language: "Tamil" },
    ],
    origin: "Indian subcontinent",
    native_range: "India, Sri Lanka, Nepal, Pakistan, Bangladesh and Bhutan.",
    introduced_range: "Feral and ornamental populations in parks and estates in many countries outside Asia.",
    migration: "Resident; does not migrate.",
    distribution: "Widespread across lowland South Asia, often close to villages and farmland.",
    habitat: "Open forest, scrub and cultivated land, usually near water.",
    diet: "Omnivorous: seeds, grain, insects and small reptiles.",
    physical_characteristics:
      "Males have an iridescent blue neck and a long train of eye-spotted feathers. Females are mostly brown with a green lower neck.",
    conservation_status: { code: "LC" },
    conservation_code: "LC",
    description:
      "A large ground-feeding bird of open country. Males display by raising and shivering their train in front of females.",
    facts: [
      "It is the national bird of India.",
      "The male's train is made of elongated upper-tail coverts, not tail feathers.",
    ],
    sources: VERIFY,
  },
  {
    id: 2,
    common_name: "House Sparrow",
    scientific_name: "Passer domesticus",
    family: "Passeridae",
    order: "Passeriformes",
    native_names: [
      { name: "Gauraiya", script_name: "गौरैया", language: "Hindi" },
      { name: "Chorui", script_name: "চড়ুই", language: "Bengali" },
    ],
    origin: "Eurasia and North Africa",
    native_range: "Most of Europe, much of Asia and North Africa.",
    introduced_range: "The Americas, southern Africa, Australia and New Zealand, among others.",
    migration: "Mostly resident.",
    distribution: "One of the most widely distributed wild birds, closely tied to human settlement.",
    habitat: "Towns, villages and farmland.",
    diet: "Mainly seeds and grain; nestlings are fed insects.",
    physical_characteristics:
      "Small and stocky. Males have a grey crown, chestnut nape and black bib; females are plain streaked brown.",
    conservation_status: { code: "LC" },
    conservation_code: "LC",
    description:
      "A familiar small bird that nests in gaps in buildings. Numbers have fallen in several large cities.",
    facts: ["World Sparrow Day is observed on 20 March."],
    sources: VERIFY,
  },
  {
    id: 3,
    common_name: "Common Myna",
    scientific_name: "Acridotheres tristis",
    family: "Sturnidae",
    order: "Passeriformes",
    native_names: [
      { name: "Maina", script_name: "मैना", language: "Hindi" },
      { name: "Shalik", script_name: "শালিক", language: "Bengali" },
    ],
    origin: "South and Central Asia",
    native_range: "From Central Asia through the Indian subcontinent.",
    introduced_range: "Australia, New Zealand, South Africa, Hawaii, the Middle East and other regions.",
    migration: "Resident.",
    distribution: "Common in towns and open country across its native and introduced range.",
    habitat: "Open country, farmland, towns and cities.",
    diet: "Omnivorous: insects, fruit and food scraps.",
    physical_characteristics:
      "Brown body, black head, yellow bill and legs, and a patch of bare yellow skin behind the eye. White wing patches show in flight.",
    conservation_status: { code: "LC" },
    conservation_code: "LC",
    description: "A bold, noisy bird that walks rather than hops and often feeds near people.",
    facts: [
      "The IUCN Invasive Species Specialist Group lists it among the 100 of the world's worst invasive alien species.",
    ],
    sources: VERIFY,
  },
  {
    id: 4,
    common_name: "Indian Roller",
    scientific_name: "Coracias benghalensis",
    family: "Coraciidae",
    order: "Coraciiformes",
    native_names: [
      { name: "Neelkanth", script_name: "नीलकंठ", language: "Hindi" },
      { name: "Palapitta", script_name: "పాలపిట్ట", language: "Telugu" },
    ],
    origin: "West Asia and the Indian subcontinent",
    native_range: "From West Asia through the Indian subcontinent.",
    introduced_range: null,
    migration: "Mostly resident, with some local seasonal movements.",
    distribution: "Widespread in open lowland habitats across its range.",
    habitat: "Farmland, grassland and open woodland; often perches on wires.",
    diet: "Mainly large insects; also small vertebrates.",
    physical_characteristics:
      "Rufous-brown breast and bright blue wings that flash in flight.",
    conservation_status: { code: "LC" },
    conservation_code: "LC",
    description: "Sits upright on an exposed perch and drops to the ground to catch prey.",
    facts: ["Rollers are named for the tumbling display flights they perform in the breeding season."],
    sources: VERIFY,
  },
  {
    id: 5,
    common_name: "Oriental Magpie-Robin",
    scientific_name: "Copsychus saularis",
    family: "Muscicapidae",
    order: "Passeriformes",
    native_names: [{ name: "Doel", script_name: "দোয়েল", language: "Bengali" }],
    origin: "South and Southeast Asia",
    native_range: "South and Southeast Asia.",
    introduced_range: null,
    migration: "Resident.",
    distribution: "Common in gardens and villages across its range.",
    habitat: "Gardens, open woodland and villages.",
    diet: "Insects and other invertebrates.",
    physical_characteristics:
      "Males are glossy black and white with a white wing patch; females are grey where males are black. Often cocks its tail.",
    conservation_status: { code: "LC" },
    conservation_code: "LC",
    description: "A tuneful songbird that sings from exposed perches, especially at dawn.",
    facts: ["It is the national bird of Bangladesh."],
    sources: VERIFY,
  },
  {
    id: 6,
    common_name: "Rose-ringed Parakeet",
    scientific_name: "Psittacula krameri",
    family: "Psittaculidae",
    order: "Psittaciformes",
    native_names: [{ name: "Tota", script_name: "तोता", language: "Hindi" }],
    origin: "Sub-Saharan Africa and the Indian subcontinent",
    native_range: "A belt of sub-Saharan Africa and the Indian subcontinent.",
    introduced_range: "Feral populations in many cities, including in Europe and the Middle East.",
    migration: "Resident.",
    distribution: "Widespread in its native range and established in many cities elsewhere.",
    habitat: "Woodland, farmland, parks and city trees.",
    diet: "Seeds, fruit, buds, nectar and grain.",
    physical_characteristics:
      "Bright green with a long tail and a red hooked bill. Males have a black and rose ring around the neck.",
    conservation_status: { code: "LC" },
    conservation_code: "LC",
    description: "A loud, social parrot that roosts communally.",
    facts: ["It is one of the most widespread introduced parrot species."],
    sources: VERIFY,
  },
];
