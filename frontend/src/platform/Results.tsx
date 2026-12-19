import { CategoryIcon } from './Media'
import { Podium } from './Podium'
import { Empty } from './ui'
import type { Result } from './types'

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
          {final &&
            (result.podium.length ? (
              <Podium entries={result.podium} />
            ) : (
              <Empty>В этой номинации нет голосов.</Empty>
            ))}
          <ul className="result-totals" aria-label="Очки по претендентам">
            {!final &&
              result.totals.map((entry) => (
                <li key={entry.id}>
                  <span>
                    {entry.title}
                    {!final &&
                      entry.points > 0 &&
                      entry.points === result.totals[0].points && (
                        <small className="result-leader">Лидирует</small>
                      )}
                  </span>
                  <strong>
                    {entry.points} очк. · первых: {entry.first_places}
                  </strong>
                </li>
              ))}
          </ul>
        </article>
      ))}
    </div>
  )
}
