export default function IterationControls({
  plot,
  step,
  onChange,
  playing,
  onToggle,
}) {
  const total = plot.steps.length
  const current = plot.steps[step]
  const interpolation = [
    'vandermonde',
    'lagrange',
    'neville',
    'divided_differences',
    'hermite',
    'cubic_spline',
  ].includes(plot.kind)
  const integration = [
    'trapezoid',
    'simpson_1_3',
    'simpson_3_8',
    'romberg',
    'adaptive',
    'gaussian',
  ].includes(plot.kind)
  const odeOrSystem = [
    'gauss_trivial',
    'gauss_partial',
    'gauss_scaled',
    'euler',
    'taylor2',
    'modified_euler',
    'midpoint',
    'rk4',
  ].includes(plot.kind)
  const hasValue = interpolation || integration || odeOrSystem

  return (
    <section className="lab-panel iteration-panel">
      <div className="iteration-heading">
        <div>
          <span className="lab-eyebrow">Procedimiento</span>
          <h3>
            {hasValue ? current.label : 'Iteración'}
            {' · '}{step + 1} de {total}
          </h3>
        </div>
        <strong>{Number(hasValue ? (current.value ?? 0) : (current.next_x ?? 0)).toFixed(8)}</strong>
      </div>

      {integration && (
        <div style={{ fontSize: '0.8rem', color: '#a5b4c8' }}>
          {`Intervalo [${Number(current.a.toPrecision(5))}, ${Number(current.b.toPrecision(5))}]`}
          {' · Aporte: '}{Number(current.contribution ?? 0).toFixed(8)}
          {' · Integral acumulada'}
        </div>
      )}

      {interpolation && (
        <div style={{ fontSize: '0.8rem', color: '#a5b4c8' }}>
          {plot.kind === 'lagrange'
            ? `Suma acumulada · Aporte: ${Number(current.contribution ?? 0).toFixed(8)}`
            : 'Aproximación acumulada para el paso seleccionado'}
          {plot.extrapolation && ' · Extrapolación'}
        </div>
      )}

      <input
        aria-label="Seleccionar iteración"
        type="range"
        min={0}
        max={total - 1}
        value={step}
        onChange={event => onChange(Number(event.target.value))}
      />

      <div className="iteration-actions">
        <button
          disabled={step === 0}
          onClick={() => onChange(step - 1)}
        >
          ‹ Anterior
        </button>

        <button disabled={total <= 1} onClick={onToggle}>
          {playing ? 'Pausar' : 'Reproducir'}
        </button>

        <button onClick={() => onChange(0)}>
          Reiniciar
        </button>

        <button
          disabled={step === total - 1}
          onClick={() => onChange(step + 1)}
        >
          Siguiente ›
        </button>
      </div>
    </section>
  )
}