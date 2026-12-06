import './styles.css'

export const metadata = {
  title: 'BioVerse | Biology study demo',
  description: 'Explore sample biology explanations and see the references behind them.',
}

export default function Layout({ children }) {
  return <html lang="en"><body>{children}</body></html>
}
