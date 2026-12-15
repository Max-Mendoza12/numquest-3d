import { useMemo } from 'react'
import { useThree } from '@react-three/fiber'
import { Line, Text, OrbitControls, OrthographicCamera } from '@react-three/drei'

import IntegrationGeometry from './IntegrationGeometry.jsx'

const COLORS = {
  curve: '#22d3ee',
  tangent: '#f59e0b',
  iteration: '#a78bfa',
  root: '#34d399',
  grid: '#334155',
  axis: '#94a3b8',
  text: '#cbd5e1',
}

function Point({ position, color, radius = 0.065 }) {
  return (
    <mesh position={position}>
      <sphereGeometry args={[radius, 20, 20]} />
      <meshBasicMaterial color={color} />
    </mesh>
  )
}

export function NewtonPlot({ plot, step = 0, width = 5.4 }) {
  const index = Math.min(
    Math.max(step, 0),
    plot.steps.length - 1
  )
  const active = plot.steps[index]

  const geometry = useMemo(() => {
    const [xmin, xmax] = plot.domain
    const [ymin, ymax] = plot.range

    const X = x => -width / 2 + width * ((x - xmin) / (xmax - xmin))
    const Y = y => -1.65 + 3.3 * ((y - ymin) / (ymax - ymin))

    const activeSamples = active?.samples ?? plot.samples
    const segments = []
    let current = []

    for (const [x, y] of activeSamples) {
      if (!Number.isFinite(y)) {
        if (current.length > 1) segments.push(current)
        current = []
        continue
      }

      const point = [X(x), Y(y), 0]

      if (
        current.length &&
        Math.abs(point[1] - current.at(-1)[1]) > 1.2
      ) {
        if (current.length > 1) segments.push(current)
        current = []
      }

      current.push(point)
    }

    if (current.length > 1) segments.push(current)

    const xTicks = Array.from(
      { length: 7 },
      (_, i) => xmin + (xmax - xmin) * i / 6
    )

    const yTicks = Array.from(
      { length: 7 },
      (_, i) => ymin + (ymax - ymin) * i / 6
    )

    return { X, Y, segments, xTicks, yTicks, xmin, xmax, ymin, ymax }
  }, [plot, active, width])

  const { X, Y, segments, xTicks, yTicks, xmin, xmax, ymin, ymax } = geometry

  const isBisection = plot.kind === 'bisection'
  const isFalsePosition = plot.kind === 'false_position'
  const isBracket = isBisection || isFalsePosition
  const isFixedPoint = ['fixed_point', 'aitken'].includes(plot.kind)
  const isAitken = plot.kind === 'aitken'
  const isSecant = plot.kind === 'secant'
  const isSteffensen = plot.kind === 'steffensen'
  const isMuller = ['muller', 'horner', 'bairstow'].includes(plot.kind)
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
  const isRoot = !isInterpolation && !isIntegration

  const format = n => Number(n.toPrecision(4)).toString()

  const point = !isRoot
    ? null
    : [X(active.x), Y(active.fx), 0.04]

  const next = !isRoot
    ? null
    : isFixedPoint
      ? [X(active.next_x), Y(active.next_x), 0.04]
      : [X(active.next_x), Y(0), 0.04]

  const finalStep = index === plot.steps.length - 1

  let tangent = null

  if (isRoot && !isBracket && !isFixedPoint && plot.kind !== 'muller' && plot.kind !== 'bairstow' && Number.isFinite(active.slope) && active.slope !== 0) {
    const tx1 = active.x + (ymin - active.fx) / active.slope
    const tx2 = active.x + (ymax - active.fx) / active.slope

    const left = Math.max(xmin, Math.min(tx1, tx2))
    const right = Math.min(xmax, Math.max(tx1, tx2))

    const lineY = x => active.fx + active.slope * (x - active.x)

    if (left <= right) {
      tangent = [
        [X(left), Y(lineY(left)), 0.035],
        [X(right), Y(lineY(right)), 0.035],
      ]
    }
  }

  const identityLine = useMemo(() => {
    if (!isFixedPoint) return null
    const lo = Math.max(xmin, ymin)
    const hi = Math.min(xmax, ymax)
    if (lo >= hi) return null
    return [
      [X(lo), Y(lo), 0.015],
      [X(hi), Y(hi), 0.015],
    ]
  }, [isFixedPoint, xmin, xmax, ymin, ymax, X, Y])

  const mullerParabola = useMemo(() => {
    if (!isMuller || !Array.isArray(active?.parabola)) return null
    const pts = active.parabola
      .filter(([px, py]) => Number.isFinite(px) && Number.isFinite(py) && px >= xmin && px <= xmax && py >= ymin && py <= ymax)
      .map(([px, py]) => [X(px), Y(py), 0.035])
    return pts.length > 1 ? pts : null
  }, [isMuller, active, xmin, xmax, ymin, ymax, X, Y])

  return (
    <group>
      <mesh position={[0, 0, -0.06]}>
        <planeGeometry args={[width + 0.25, 3.55]} />
        <meshBasicMaterial
          color="#102039"
          transparent
          opacity={0.72}
        />
      </mesh>

      {xTicks.map((x, i) => (
        <group key={`x-${i}`}>
          <Line
            points={[[X(x), -1.65, 0], [X(x), 1.65, 0]]}
            color={COLORS.grid}
            lineWidth={0.8}
          />

          <Text
            position={[X(x), -1.84, 0]}
            fontSize={0.12}
            color={COLORS.text}
          >
            {format(x)}
          </Text>
        </group>
      ))}

      {yTicks.map((y, i) => (
        <group key={`y-${i}`}>
          <Line
            points={[[-width / 2, Y(y), 0], [width / 2, Y(y), 0]]}
            color={COLORS.grid}
            lineWidth={0.8}
          />

          <Text
            position={[-width / 2 - 0.14, Y(y), 0]}
            fontSize={0.12}
            color={COLORS.text}
            anchorX="right"
          >
            {format(y)}
          </Text>
        </group>
      ))}

      <Line
        points={[[-width / 2, Y(0), 0.01], [width / 2, Y(0), 0.01]]}
        color={COLORS.axis}
        lineWidth={2}
      />

      {xmin <= 0 && xmax >= 0 && (
        <Line
          points={[[X(0), -1.65, 0.01], [X(0), 1.65, 0.01]]}
          color={COLORS.axis}
          lineWidth={2}
        />
      )}

      {segments.map((segment, i) => (
        <Line
          key={i}
          points={segment}
          color={COLORS.curve}
          lineWidth={3}
        />
      ))}

      {isIntegration ? (
        <IntegrationGeometry
          plot={plot}
          index={index}
          X={X}
          Y={Y}
        />
      ) : isInterpolation ? (
        <group>
          {plot.nodes.map(([x, y], i) => (
            <Point
              key={i}
              position={[X(x), Y(y), 0.04]}
              color={active.node_indices.includes(i)
                ? COLORS.tangent : COLORS.iteration}
              radius={active.node_indices.includes(i)
                ? 0.09 : 0.065}
            />
          ))}

          <Line
            points={[
              [X(plot.evaluation[0]), Y(0), 0.025],
              [X(plot.evaluation[0]), Y(plot.evaluation[1]), 0.025],
            ]}
            color={COLORS.root}
            dashed
            dashSize={0.08}
            gapSize={0.05}
            lineWidth={2}
          />

          <Point
            position={[
              X(plot.evaluation[0]),
              Y(plot.evaluation[1]),
              0.08,
            ]}
            color={COLORS.root}
            radius={0.10}
          />
        </group>
      ) : (
        <>
          {isBracket && (
            <group>
              <mesh position={[
                (X(active.a) + X(active.b)) / 2,
                0,
                -0.015
              ]}>
                <planeGeometry args={[
                  Math.abs(X(active.b) - X(active.a)),
                  3.3
                ]} />
                <meshBasicMaterial
                  color="#a78bfa"
                  transparent
                  opacity={0.18}
                  depthWrite={false}
                />
              </mesh>

              {[active.a, active.b].map((x, i) => (
                <Line
                  key={i}
                  points={[[X(x), -1.65, 0.02], [X(x), 1.65, 0.02]]}
                  color={COLORS.iteration}
                  dashed
                  dashSize={0.08}
                  gapSize={0.05}
                  lineWidth={2}
                />
              ))}

              <Point
                position={[X(active.a), Y(active.fa), 0.04]}
                color={COLORS.iteration}
              />
              <Point
                position={[X(active.b), Y(active.fb), 0.04]}
                color={COLORS.iteration}
              />

              {isFalsePosition && (
                <Line
                  points={[
                    [X(active.a), Y(active.fa), 0.035],
                    [X(active.b), Y(active.fb), 0.035],
                  ]}
                  color={COLORS.tangent}
                  dashed
                  dashSize={0.10}
                  gapSize={0.06}
                  lineWidth={2.5}
                />
              )}
            </group>
          )}

          {isFixedPoint && (
            <group>
              {identityLine && (
                <Line
                  points={identityLine}
                  color={COLORS.axis}
                  dashed
                  dashSize={0.10}
                  gapSize={0.06}
                  lineWidth={1.8}
                />
              )}

              {isAitken && Number.isFinite(active.x1) && Number.isFinite(active.x2) ? (
                <>
                  <Line
                    points={[
                      [X(active.x), Y(active.x), 0.035],
                      [X(active.x), Y(active.x1), 0.035],
                      [X(active.x1), Y(active.x1), 0.035],
                      [X(active.x1), Y(active.x2), 0.035],
                      [X(active.x2), Y(active.x2), 0.035],
                    ]}
                    color={COLORS.iteration}
                    lineWidth={2.0}
                  />
                  <Line
                    points={[
                      [X(active.x2), Y(active.x2), 0.04],
                      [X(active.next_x), Y(active.next_x), 0.04],
                    ]}
                    color={COLORS.tangent}
                    dashed
                    dashSize={0.08}
                    gapSize={0.04}
                    lineWidth={2.5}
                  />
                </>
              ) : (
                <Line
                  points={[
                    [X(active.x), Y(active.x), 0.035],
                    [X(active.x), Y(active.fx), 0.035],
                    [X(active.next_x), Y(active.next_x), 0.035],
                  ]}
                  color={COLORS.tangent}
                  lineWidth={2.5}
                />
              )}
            </group>
          )}

          {tangent && (
            <Line
              points={tangent}
              color={COLORS.tangent}
              dashed
              dashSize={0.10}
              gapSize={0.06}
              lineWidth={2.5}
            />
          )}

          {isSecant && (
            <Point
              position={[
                X(active.previous_x),
                Y(active.previous_fx),
                0.04
              ]}
              color={COLORS.iteration}
            />
          )}

          {isSteffensen && Number.isFinite(active.aux_x) && Number.isFinite(active.aux_fx) && (
            <Point
              position={[
                X(active.aux_x),
                Y(active.aux_fx),
                0.04
              ]}
              color={COLORS.iteration}
            />
          )}

          {isMuller && (
            <group>
              {mullerParabola && (
                <Line
                  points={mullerParabola}
                  color={COLORS.tangent}
                  dashed
                  dashSize={0.09}
                  gapSize={0.05}
                  lineWidth={2.4}
                />
              )}
              {[active.p0, active.p1, active.p2]
                .filter(Boolean)
                .map((pt, i) => (
                  <Point
                    key={i}
                    position={[X(pt[0]), Y(pt[1]), 0.04]}
                    color={COLORS.iteration}
                  />
                ))}
            </group>
          )}

          {!isFixedPoint && (
            <Line
              points={[
                [X(active.x), Y(0), 0.025],
                point
              ]}
              color={COLORS.iteration}
              dashed
              dashSize={0.07}
              gapSize={0.04}
              lineWidth={1.5}
            />
          )}

          <Point
            position={point}
            color={COLORS.iteration}
          />

          <Point
            position={next}
            color={finalStep && plot.converged
              ? COLORS.root
              : COLORS.tangent}
            radius={0.08}
          />
        </>
      )}

      <Text
        position={[0, 2.08, 0]}
        fontSize={0.19}
        color={COLORS.curve}
        maxWidth={width}
      >
        {plot.title ?? `${isFixedPoint ? 'g(x)' : 'f(x)'} = ${plot.expression}`}
      </Text>

      <Text
        position={[0, -2.16, 0]}
        fontSize={0.15}
        color={COLORS.iteration}
      >
        {active.label
          ? active.label
          : isInterpolation || isIntegration
            ? `${active.label}: ${active.value.toFixed(8)}`
            : `Iteración ${index + 1}: x = ${active.next_x.toFixed(8)}`}
      </Text>

      <Text
        position={[width / 2 + 0.23, Y(0), 0]}
        fontSize={0.14}
        color={COLORS.text}
      >
        x
      </Text>
    </group>
  )
}

export default function NewtonScene({ plot, step }) {
  const size = useThree(state => state.size)

  const zoom = Math.max(
    1,
    Math.min(size.height / 4.65, size.width / 4.2)
  )

  const width = Math.max(
    2,
    Math.min(14, size.width / zoom - 1.05)
  )

  return (
    <>
      <OrthographicCamera
        makeDefault
        position={[0, 0, 8]}
        zoom={zoom}
        near={0.1}
        far={100}
      />

      <OrbitControls
        makeDefault
        enableDamping
        dampingFactor={0.12}
        enableRotate={false}
        enablePan={false}
        zoomSpeed={0.30}
        minZoom={zoom * 0.75}
        maxZoom={zoom * 3}
      />

      <NewtonPlot
        plot={plot}
        step={step}
        width={width}
      />
    </>
  )
}