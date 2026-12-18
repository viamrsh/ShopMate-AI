
import React, { useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { OrbitControls, ContactShadows } from "@react-three/drei";
import * as THREE from "three";


// ==========================================
// 1. REUSABLE 3D SHAPE
// ==========================================

function Shape({
  position,
  scale,
  color,
  rotation = [0, 0, 0]
}) {
  return (
    <mesh
      position={position}
      scale={scale}
      rotation={rotation}
      castShadow
    >
      <sphereGeometry args={[1, 40, 32]} />

      <meshStandardMaterial
        color={color}
        roughness={0.75}
      />
    </mesh>
  );
}


// ==========================================
// 2. AVATAR CHARACTER
// ==========================================

function Character({
  status = "idle",
  audioLevel = null
}) {

  const head = useRef();
  const body = useRef();
  const leftEye = useRef();
  const rightEye = useRef();
  const mouth = useRef();

  const skin = "#C99572";
  const hair = "#242126";
  const shirt = "#176B87";

  const blinkTimer = useRef(0);
  const nextBlink = useRef(3);


  // ========================================
  // 3. REAL-TIME ANIMATION
  // ========================================

  useFrame((state, delta) => {

    const t = state.clock.elapsedTime;

    if (!head.current || !mouth.current) {
      return;
    }

    let targetX = 0;
    let targetY = Math.sin(t * 0.7) * 0.04;
    let targetZ = 0;

    let mouthOpening = 0.15;


    // IDLE ANIMATION

    if (status === "idle") {

      targetX = Math.sin(t * 0.8) * 0.025;

    }


    // LISTENING ANIMATION

    if (status === "listening") {

      targetX = -0.06;
      targetZ = 0.06;

    }


    // THINKING ANIMATION

    if (status === "thinking") {

      targetX = -0.08;
      targetY = 0.12;
      targetZ = -0.08;

    }


    // SPEAKING ANIMATION

    if (status === "speaking") {

      targetX = Math.sin(t * 3) * 0.025;

      targetY = Math.sin(t * 1.5) * 0.05;

      mouthOpening = audioLevel !== null
  ? 0.08 + Math.pow(
      THREE.MathUtils.clamp(audioLevel, 0, 1),
      0.8
    ) * 1.1
  : 0.15 + Math.abs(
      Math.sin(t * 12)
    ) * 0.65;

    }


    // SMOOTH HEAD MOVEMENTS

    head.current.rotation.x = THREE.MathUtils.damp(
      head.current.rotation.x,
      targetX,
      6,
      delta
    );

    head.current.rotation.y = THREE.MathUtils.damp(
      head.current.rotation.y,
      targetY,
      6,
      delta
    );

    head.current.rotation.z = THREE.MathUtils.damp(
      head.current.rotation.z,
      targetZ,
      6,
      delta
    );


    // BREATHING ANIMATION

    if (body.current) {

      body.current.position.y =
        Math.sin(t * 1.5) * 0.008;

    }


    // AUTOMATIC EYE BLINKING

    blinkTimer.current += delta;

    let blinkScale = 1;

    if (blinkTimer.current >= nextBlink.current) {

      const blinkTime =
        blinkTimer.current - nextBlink.current;

      if (blinkTime < 0.18) {

        blinkScale = Math.max(
          0.06,
          1 - Math.sin(
            (blinkTime / 0.18) * Math.PI
          )
        );

      } else {

        blinkTimer.current = 0;

        nextBlink.current =
          2.5 + Math.random() * 3;

      }

    }

    if (leftEye.current && rightEye.current) {

      leftEye.current.scale.y = blinkScale;

      rightEye.current.scale.y = blinkScale;

    }


    // SMOOTH MOUTH MOVEMENT

    mouth.current.scale.y = THREE.MathUtils.damp(
      mouth.current.scale.y,
      mouthOpening,
      15,
      delta
    );

  });


  // ========================================
  // 4. CHARACTER GEOMETRY
  // ========================================

  return (

    <group ref={body}>

      {/* BODY */}

      <Shape
        position={[0, 0.65, 0]}
        scale={[0.72, 0.85, 0.36]}
        color={shirt}
      />


      {/* LEFT SHOULDER */}

      <Shape
        position={[-0.58, 0.9, 0]}
        scale={[0.32, 0.38, 0.32]}
        color={shirt}
      />


      {/* RIGHT SHOULDER */}

      <Shape
        position={[0.58, 0.9, 0]}
        scale={[0.32, 0.38, 0.32]}
        color={shirt}
      />


      {/* NECK */}

      <Shape
        position={[0, 1.38, 0]}
        scale={[0.21, 0.35, 0.21]}
        color={skin}
      />


      {/* LEFT SHIRT COLLAR */}

      <Shape
        position={[-0.17, 1.18, 0.25]}
        scale={[0.18, 0.07, 0.07]}
        rotation={[0, 0, -0.4]}
        color="#E2E8F0"
      />


      {/* RIGHT SHIRT COLLAR */}

      <Shape
        position={[0.17, 1.18, 0.25]}
        scale={[0.18, 0.07, 0.07]}
        rotation={[0, 0, 0.4]}
        color="#E2E8F0"
      />


      {/* HEAD */}

      <group
        ref={head}
        position={[0, 1.95, 0]}
      >

        {/* FACE */}

        <Shape
          position={[0, 0, 0]}
          scale={[0.48, 0.62, 0.43]}
          color={skin}
        />


        {/* LEFT EAR */}

        <Shape
          position={[-0.48, -0.02, 0]}
          scale={[0.10, 0.16, 0.10]}
          color={skin}
        />


        {/* RIGHT EAR */}

        <Shape
          position={[0.48, -0.02, 0]}
          scale={[0.10, 0.16, 0.10]}
          color={skin}
        />


        {/* HAIR */}

        <Shape
          position={[0, 0.39, -0.04]}
          scale={[0.49, 0.30, 0.44]}
          color={hair}
        />

        <Shape
          position={[-0.18, 0.37, 0.23]}
          scale={[0.30, 0.16, 0.23]}
          rotation={[0, 0, -0.25]}
          color={hair}
        />


        {/* LEFT EYEBROW */}

        <Shape
          position={[-0.18, 0.19, 0.38]}
          scale={[0.105, 0.025, 0.025]}
          rotation={[0, 0, 0.06]}
          color={hair}
        />


        {/* RIGHT EYEBROW */}

        <Shape
          position={[0.18, 0.19, 0.38]}
          scale={[0.105, 0.025, 0.025]}
          rotation={[0, 0, -0.06]}
          color={hair}
        />


        {/* LEFT EYE */}

        <group
          ref={leftEye}
          position={[-0.18, 0.09, 0.39]}
        >

          {/* Eye white */}

          <Shape
            position={[0, 0, 0]}
            scale={[0.105, 0.065, 0.045]}
            color="#FFFFFF"
          />

          {/* Iris */}

          <Shape
            position={[0, 0, 0.035]}
            scale={[0.043, 0.046, 0.022]}
            color="#513627"
          />

          {/* Pupil */}

          <Shape
            position={[0, 0, 0.051]}
            scale={[0.023, 0.027, 0.013]}
            color="#111111"
          />

          {/* Eye reflection */}

          <Shape
            position={[-0.009, 0.012, 0.063]}
            scale={[0.009, 0.009, 0.005]}
            color="#FFFFFF"
          />

        </group>


        {/* RIGHT EYE */}

        <group
          ref={rightEye}
          position={[0.18, 0.09, 0.39]}
        >

          {/* Eye white */}

          <Shape
            position={[0, 0, 0]}
            scale={[0.105, 0.065, 0.045]}
            color="#FFFFFF"
          />

          {/* Iris */}

          <Shape
            position={[0, 0, 0.035]}
            scale={[0.043, 0.046, 0.022]}
            color="#513627"
          />

          {/* Pupil */}

          <Shape
            position={[0, 0, 0.051]}
            scale={[0.023, 0.027, 0.013]}
            color="#111111"
          />

          {/* Eye reflection */}

          <Shape
            position={[-0.009, 0.012, 0.063]}
            scale={[0.009, 0.009, 0.005]}
            color="#FFFFFF"
          />

        </group>


        {/* NOSE */}

        <Shape
          position={[0, -0.07, 0.43]}
          scale={[0.075, 0.13, 0.09]}
          color={skin}
        />


        {/* ANIMATED MOUTH */}

        <group
          ref={mouth}
          position={[0, -0.25, 0.40]}
        >

          {/* Mouth opening */}

          <Shape
            position={[0, 0, 0]}
            scale={[0.13, 0.085, 0.025]}
            color="#642E2E"
          />

          {/* Teeth */}

          <Shape
            position={[0, 0.035, 0.023]}
            scale={[0.09, 0.025, 0.012]}
            color="#F5F5F5"
          />

        </group>

      </group>

    </group>

  );

}


// ==========================================
// 5. MAIN AVATAR COMPONENT
// ==========================================

export default function Avatar({
  status = "idle",
  audioLevel = null
}) {

  return (

    <div
      style={{
        width: "100%",
        height: "500px",
        borderRadius: "20px",
        overflow: "hidden",
        background: "#101D30"
      }}
    >

      <Canvas
        shadows
        dpr={[1, 1.5]}
        camera={{
          position: [0, 1.8, 4.5],
          fov: 42
        }}
      >

        {/* BACKGROUND */}

        <color
          attach="background"
          args={["#101D30"]}
        />


        {/* AMBIENT LIGHT */}

        <ambientLight intensity={1.3} />


        {/* MAIN LIGHT */}

        <directionalLight
          position={[3, 5, 4]}
          intensity={2.5}
          castShadow
        />


        {/* SECONDARY LIGHT */}

        <directionalLight
          position={[-3, 2, 2]}
          intensity={1}
          color="#9AC8FF"
        />


        {/* 3D CHARACTER */}

        <Character
          status={status}
          audioLevel={audioLevel}
        />


        {/* SHADOW */}

        <ContactShadows
          position={[0, -0.2, 0]}
          opacity={0.4}
          scale={5}
          blur={2}
          far={4}
        />


        {/* MOUSE CONTROLS */}

        <OrbitControls
          target={[0, 1.45, 0]}
          enableZoom={false}
          enablePan={false}
          minPolarAngle={1.3}
          maxPolarAngle={1.8}
          minAzimuthAngle={-0.4}
          maxAzimuthAngle={0.4}
        />

      </Canvas>

    </div>

  );

}
