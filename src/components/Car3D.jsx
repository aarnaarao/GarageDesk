import { useState } from 'react'
import { Canvas } from '@react-three/fiber'
import { OrbitControls, RoundedBox } from '@react-three/drei'
import { PARTS } from '../data/constants'
const POS = { hl: [0, 0.64, 2.1], en: [-0.45, 0.92, 1.25], ba: [0.45, 0.92, 1.25], fl: [-1.3, 0.42, 1.3], fr: [1.3, 0.42, 1.3], br: [0, 0.3, 2.12],
  ac: [0, 1.5, -0.25], rl: [-1.3, 0.42, -1.3], rr: [1.3, 0.42, -1.3], su: [0, 0.3, -0.9], tl: [-0.55, 0.7, -2.12], ex: [0.5, 0.32, -2.14] }
function Spot({ part, on, readOnly, onToggle }) {
  const [hover, setHover] = useState(false)
  return (
    <mesh position={POS[part.id]} scale={hover ? 1.4 : 1}
      onClick={(e) => { e.stopPropagation(); onToggle(part) }}
      onPointerOver={(e) => { e.stopPropagation(); if (!readOnly) { setHover(true); document.body.style.cursor = 'pointer' } }}
      onPointerOut={() => { setHover(false); document.body.style.cursor = '' }}>
      <sphereGeometry args={[on ? 0.18 : 0.14, 20, 20]} />
      <meshBasicMaterial color={on ? '#E5322D' : '#ffffff'} toneMapped={false} />
    </mesh>)
}
function Car() {
  const wheels = [[-0.98, 0.38, 1.3], [0.98, 0.38, 1.3], [-0.98, 0.38, -1.3], [0.98, 0.38, -1.3]]
  return (
    <group>
      <RoundedBox args={[1.8, 0.55, 4.2]} radius={0.18} smoothness={4} position={[0, 0.62, 0]}><meshStandardMaterial color="#F5C518" roughness={0.45} metalness={0.2} /></RoundedBox>
      <RoundedBox args={[1.5, 0.5, 2]} radius={0.2} smoothness={4} position={[0, 1.12, -0.25]}><meshStandardMaterial color="#17212B" roughness={0.2} metalness={0.4} /></RoundedBox>
      <RoundedBox args={[1.5, 0.06, 1.9]} radius={0.03} position={[0, 1.38, -0.25]}><meshStandardMaterial color="#F5C518" roughness={0.45} /></RoundedBox>
      {wheels.map(([x, y, z]) => <mesh key={`${x}_${z}`} position={[x, y, z]} rotation={[0, 0, Math.PI / 2]}><cylinderGeometry args={[0.38, 0.38, 0.3, 24]} /><meshStandardMaterial color="#111111" /></mesh>)}
      <mesh position={[0, 0.01, 0]} rotation={[-Math.PI / 2, 0, 0]}><circleGeometry args={[3, 48]} /><meshBasicMaterial color="#000000" transparent opacity={0.14} /></mesh>
    </group>)
}
export default function Car3D({ value, onToggle, readOnly }) {
  return (
    <div className="car3d" aria-hidden="true">
      <Canvas frameloop="demand" dpr={[1, 1.5]} camera={{ position: [4.6, 3.2, 5.2], fov: 38 }}>
        <ambientLight intensity={0.9} /><directionalLight position={[4, 6, 3]} intensity={1.4} />
        <Car />
        {PARTS.filter((p) => !readOnly || value[p.id]).map((p) => <Spot key={p.id} part={p} on={!!value[p.id]} readOnly={readOnly} onToggle={onToggle} />)}
        <OrbitControls enablePan={false} enableZoom={false} minPolarAngle={0.3} maxPolarAngle={1.5} />
      </Canvas>
    </div>)
}
