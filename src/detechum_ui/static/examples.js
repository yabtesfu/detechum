// Example texts for demo mode only, written for this interface. Demo scores are stand ins and say
// nothing about these texts.

const ESSAY = `Many towns are closing their public libraries because fewer people borrow books. I think this is a mistake, and my own experience shows why. When I moved to this city two years ago, I did not know anyone and my English was not strong. The library near my flat became the place where I spent most evenings. It was warm, it was quiet, and nobody asked me to buy anything.
The librarians helped me find graded readers, and later they showed me how to use the online newspapers. Every Thursday there was a conversation group for adults. At first I only listened. After a few months I started to speak, and once I even led the discussion about cooking in my country.
People say that everything is on the internet now. That is partly true, but the internet does not give you a table, a printer, or a person who explains how to fill in a form. For students, older people and newcomers, a library is not only about books. It is a public room where anyone can learn without paying.
If the council wants to save money, it should open the library for fewer hours rather than close it completely. Losing it would hurt the people who have the fewest other choices.`;

// The same essay with two zero width spaces and three Cyrillic letters inside English words.
const WITH_HIDDEN = ESSAY
  .replace("public libraries", "pub\u200blic libraries")
  .replace("quiet", "qui\u0435t")
  .replace("graded readers", "gr\u0430ded re\u0430ders")
  .replace("conversation", "conver\u200bsation");

const SHORT = ESSAY.split("\n")[0];

export const EXAMPLES = [
  { name: "a student essay of about 210 words", text: ESSAY },
  { name: "the same essay with hidden characters", text: WITH_HIDDEN },
  { name: "a short text of about 70 words", text: SHORT },
];
