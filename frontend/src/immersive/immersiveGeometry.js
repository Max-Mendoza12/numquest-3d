export const MAX_STATIONS = 24
export const STATION_DISTANCE = 1.5

export const SUPPORTED_IMMERSIVE_KINDS = [
  'newton',
  'bisection',
  'false_position',
  'fixed_point',
  'newton_multiple',
  'secant',
  'steffensen',
  'muller',
  'horner',
  'newton_horner',
  'deflation',
  'aitken',
  'bairstow',
  'vandermonde',
  'lagrange',
  'neville',
  'divided_differences',
  'hermite',
  'cubic_spline',
  'diff',
  'richardson',
  'trapezoid',
  'simpson_1_3',
  'simpson_3_8',
  'romberg',
  'adaptive',
  'gaussian',
  'gauss_trivial',
  'gauss_partial',
  'gauss_scaled',
  'euler',
  'taylor2',
  'modified_euler',
  'midpoint',
  'rk4',
]

function buildCurveSegments(samples, X, Y, z) {
  if (!Array.isArray(samples)) return []
  const segments = []
  let current = []

  for (const [x, y] of samples) {
    if (!Number.isFinite(y)) {
      if (current.length > 1) segments.push(current)
      current = []
      continue
    }

    const point = [X(x), Y(y), z]

    if (current.length && Math.abs(point[1] - current.at(-1)[1]) > 1) {
      if (current.length > 1) segments.push(current)
      current = []
    }

    current.push(point)
  }

  if (current.length > 1) segments.push(current)
  return segments
}

export function buildImmersiveNewton(plot) {
  if (
    !SUPPORTED_IMMERSIVE_KINDS.includes(plot?.kind) ||
    !plot.steps?.length
  ) return null

  const visibleSteps = plot.steps.slice(0, MAX_STATIONS)
  const [xmin, xmax] = plot.domain
  const [ymin, ymax] = plot.range

  const xExtent = Math.max(Math.abs(xmin), Math.abs(xmax), 0.1)
  const yExtent = Math.max(Math.abs(ymin), Math.abs(ymax), 0.1)

  const X = x => (x / xExtent) * 3.5
  const Y = y => 1.6 + (y / yExtent) * 1.35
  const Z = iteration => -iteration * STATION_DISTANCE

  const isInterpolation = [
    'vandermonde',
    'lagrange',
    'neville',
    'divided_differences',
    'hermite',
    'cubic_spline',
  ].includes(plot.kind)
  const isIntegration = [
    'trapezoid',
    'simpson_1_3',
    'simpson_3_8',
    'romberg',
    'adaptive',
    'gaussian',
  ].includes(plot.kind)
  const isOde = [
    'euler',
    'taylor2',
    'modified_euler',
    'midpoint',
    'rk4',
  ].includes(plot.kind)
  const isLinearSystem = [
    'gauss_trivial',
    'gauss_partial',
    'gauss_scaled',
  ].includes(plot.kind)

  const stations = visibleSteps.map((step, index) => {
    const z = Z(index)

    const stepSamples = step.samples ?? plot.samples
    const segments = buildCurveSegments(stepSamples, X, Y, z)

    let tangent = null
    let areaPolygon = null

    if (
      ['newton', 'newton_multiple', 'newton_horner', 'horner', 'diff', 'richardson'].includes(plot.kind) &&
      Number.isFinite(step.slope) &&
      step.slope !== 0
    ) {
      const x1 = step.x + (ymin - step.fx) / step.slope
      const x2 = step.x + (ymax - step.fx) / step.slope
      const left = Math.max(xmin, Math.min(x1, x2))
      const right = Math.min(xmax, Math.max(x1, x2))

      if (left < right) {
        const lineY = x => step.fx + step.slope * (x - step.x)
        tangent = [
          [X(left), Y(lineY(left)), z],
          [X(right), Y(lineY(right)), z],
        ]
      }
    } else if (isOde && Number.isFinite(step.x) && Number.isFinite(step.next_x)) {
      tangent = [
        [X(step.x), Y(step.fx ?? 0), z],
        [X(step.next_x), Y(step.value ?? 0), z],
      ]
    } else if (plot.kind === 'secant' && Number.isFinite(step.previous_x) && Number.isFinite(step.x)) {
      tangent = [
        [X(step.previous_x), Y(step.previous_fx ?? 0), z],
        [X(step.x), Y(step.fx ?? 0), z],
        [X(step.next_x), Y(0), z],
      ]
    } else if (plot.kind === 'steffensen' && Number.isFinite(step.x)) {
      tangent = [
        [X(step.x), Y(step.fx ?? 0), z],
        [X(step.aux_x ?? step.x), Y(step.aux_fx ?? 0), z],
        [X(step.next_x), Y(0), z],
      ]
    } else if (plot.kind === 'bisection' && Number.isFinite(step.a) && Number.isFinite(step.b)) {
      tangent = [
        [X(step.a), Y(ymin * 0.6), z],
        [X(step.a), Y(ymax * 0.6), z],
      ]
      areaPolygon = [
        [X(step.b), Y(ymin * 0.6), z],
        [X(step.b), Y(ymax * 0.6), z],
      ]
    } else if (plot.kind === 'false_position' && Number.isFinite(step.a) && Number.isFinite(step.b)) {
      tangent = [
        [X(step.a), Y(step.fa ?? 0), z],
        [X(step.b), Y(step.fb ?? 0), z],
      ]
      areaPolygon = [
        [X(step.a), Y(0), z],
        [X(step.a), Y(step.fa ?? 0), z],
        [X(step.b), Y(step.fb ?? 0), z],
        [X(step.b), Y(0), z],
        [X(step.a), Y(0), z],
      ]
    } else if (['fixed_point', 'aitken'].includes(plot.kind) && Number.isFinite(step.x) && Number.isFinite(step.next_x)) {
      const lo = Math.max(xmin, ymin)
      const hi = Math.min(xmax, ymax)
      if (lo < hi) {
        areaPolygon = [
          [X(lo), Y(lo), z],
          [X(hi), Y(hi), z],
        ]
      }
      if (plot.kind === 'aitken' && Number.isFinite(step.x1) && Number.isFinite(step.x2)) {
        tangent = [
          [X(step.x), Y(step.x), z],
          [X(step.x), Y(step.x1), z],
          [X(step.x1), Y(step.x1), z],
          [X(step.x1), Y(step.x2), z],
          [X(step.x2), Y(step.x2), z],
          [X(step.next_x), Y(step.next_x), z],
        ]
      } else {
        tangent = [
          [X(step.x), Y(step.x), z],
          [X(step.x), Y(step.fx ?? step.next_x), z],
          [X(step.next_x), Y(step.next_x), z],
        ]
      }
    } else if (['muller', 'horner', 'bairstow'].includes(plot.kind) && Array.isArray(step.parabola) && step.parabola.length > 1) {
      tangent = step.parabola
        .filter(([px, py]) => Number.isFinite(px) && Number.isFinite(py) && px >= xmin && px <= xmax && py >= ymin && py <= ymax)
        .map(([px, py]) => [X(px), Y(py), z])
    } else if (isIntegration && Array.isArray(step.points) && step.points.length > 1) {
      const topCurve = step.points.map(([px, py]) => [X(px), Y(py), z])
      areaPolygon = [
        [X(step.a), Y(0), z],
        ...topCurve,
        [X(step.b), Y(0), z],
        [X(step.a), Y(0), z],
      ]
    }

    let currentPoint
    let nextPoint
    let primaryValue

    if (isInterpolation) {
      const evalX = plot.evaluation?.[0] ?? (xmin + xmax) / 2
      const val = step.value ?? 0
      currentPoint = [X(evalX), Y(0), z]
      nextPoint = [X(evalX), Y(val), z]
      primaryValue = val
    } else if (isIntegration) {
      const midX = ((step.a ?? xmin) + (step.b ?? xmax)) / 2
      const midPt = step.points?.[Math.floor(step.points.length / 2)]
      const val = step.value ?? 0
      currentPoint = [X(step.a ?? xmin), Y(step.points?.[0]?.[1] ?? 0), z]
      nextPoint = [X(midPt?.[0] ?? midX), Y(midPt?.[1] ?? 0), z]
      primaryValue = val
    } else if (isOde) {
      const currT = step.x ?? 0
      const currY = step.fx ?? 0
      const nxtT = step.next_x ?? currT
      const nxtY = step.value ?? currY
      currentPoint = [X(currT), Y(currY), z]
      nextPoint = [X(nxtT), Y(nxtY), z]
      primaryValue = nxtY
    } else if (isLinearSystem) {
      const currX = step.x ?? 0
      const currY = step.fx ?? 0
      const nxtX = step.next_x ?? currX
      const nxtY = step.value ?? currY
      currentPoint = [X(currX), Y(currY), z]
      nextPoint = [X(nxtX), Y(nxtY), z]
      primaryValue = nxtY
    } else if (['fixed_point', 'aitken'].includes(plot.kind)) {
      const currX = step.x ?? 0
      const nxtX = step.next_x ?? currX
      currentPoint = [X(currX), Y(nxtX), z]
      nextPoint = [X(nxtX), Y(nxtX), z]
      primaryValue = nxtX
    } else {
      const currX = step.x ?? step.next_x ?? 0
      const currY = step.fx ?? 0
      const nxtX = step.next_x ?? currX
      currentPoint = [X(currX), Y(currY), z]
      nextPoint = [X(nxtX), Y(0), z]
      primaryValue = nxtX
    }

    return {
      index,
      z,
      segments,
      tangent,
      areaPolygon,
      current: currentPoint,
      next: nextPoint,
      primaryValue,
      label: step.label ?? `Iteración ${index + 1}`,
      data: step,
    }
  })

  return {
    stations,
    xmin,
    xmax,
    ymin,
    ymax,
    X,
    Y,
    Z,
    depth: Math.abs(Z(stations.length - 1)),
  }
}