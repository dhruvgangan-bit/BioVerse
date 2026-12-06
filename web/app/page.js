'use client'

import { useState } from 'react'

const examples = [
  {
    topic: 'Photosynthesis',
    question: 'How does a plant turn sunlight into stored energy?',
    answer: 'Chlorophyll absorbs light. The plant uses that energy to make ATP and NADPH, which help it build sugars from carbon dioxide. Oxygen is released when water is split in the light reactions.',
    source: '8.1 Overview of Photosynthesis',
    url: 'https://openstax.org/books/biology-2e/pages/8-1-overview-of-photosynthesis',
  },
  {
    topic: 'Gas exchange',
    question: 'How does oxygen get from the lungs into the blood?',
    answer: 'In the lungs, oxygen diffuses from the air in tiny sacs called alveoli into nearby capillaries. Carbon dioxide diffuses in the opposite direction and leaves the body when you breathe out.',
    source: '39.1 Systems of Gas Exchange',
    url: 'https://openstax.org/books/biology-2e/pages/39-1-systems-of-gas-exchange',
  },
  {
    topic: 'Biomolecules',
    question: 'How are large biological molecules broken into smaller units?',
    answer: 'Hydrolysis breaks a chemical bond by using a water molecule. During digestion, enzymes help hydrolyse large molecules such as proteins into smaller units that the body can absorb.',
    source: '3.1 Synthesis of Biological Macromolecules',
    url: 'https://openstax.org/books/biology-2e/pages/3-1-synthesis-of-biological-macromolecules',
  },
]

export default function StudyDemo() {
  const [selected, setSelected] = useState(0)
  const example = examples[selected]

  return (
    <main>
      <header>
        <p className="brand">BioVerse</p>
        <h1>Biology study demo</h1>
        <p className="intro">Choose a sample question to see an explanation and its reference.</p>
      </header>
      <div className="topics" role="group" aria-label="Sample topics">
        {examples.map(({ topic }, index) => (
          <button key={topic} type="button" aria-pressed={index === selected} onClick={() => setSelected(index)}>
            {topic}
          </button>
        ))}
      </div>
      <article aria-live="polite">
        <h2>{example.question}</h2>
        <p>{example.answer}</p>
        <aside>
          <p className="source-label">Further reading in OpenStax Biology 2e</p>
          <a href={example.url}>{example.source}</a>
        </aside>
      </article>
    </main>
  )
}
