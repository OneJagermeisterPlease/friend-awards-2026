import { CategoryIcon, NomineeMedia } from './Media'
import type { Result } from './types'
import { Empty } from './ui'

export function ResultCards({
  results,
  final,
}: {
  results: Result[]
  final: boolean
}) {
  return (
    <div className="stack">
      {results.map((result) => (
        <article className="panel result-card" key={result.id}>
          <div className="section-title">
            <CategoryIcon url={result.icon_url} />
            <h2>{result.title}</h2>
          </div>
          {final && <Podium podium={result.podium} />}
          <ul className="result-totals" aria-label="Голоса по претендентам">
            {!final &&
              result.totals.map((entry) => (
                <li key={entry.id}>
                  <span>
                    {entry.title}
                    {!final &&
                      entry.votes > 0 &&
                      entry.votes === result.totals[0].votes && (
                        <small className="result-leader">Лидирует</small>
                      )}
                  </span>
                  <strong>{entry.votes}</strong>
                </li>
              ))}
          </ul>
        </article>
      ))}
    </div>
  )
}

function Podium({ podium }: { podium: Result['podium'] }) {
  if (!podium.length) return <Empty>В этой номинации нет голосов.</Empty>
  return (
    <div className="nominee-grid">
      {podium.map((winner) => (
        <div key={winner.id}>
          <NomineeMedia nominee={winner} />
          <h3>
            {winner.rank} место · {winner.title}
          </h3>
          <p>Голосов: {winner.votes}</p>
          {winner.description && <p>{winner.description}</p>}
        </div>
      ))}
    </div>
  )
}
