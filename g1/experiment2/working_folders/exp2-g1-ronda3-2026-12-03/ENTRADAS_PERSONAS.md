# Ronda 3 · entradas de personas · BORRADOR v0 para que lo apruebe Adrián · 3-dic-2026

**Qué es esto.** Lo que el documento de Renxi deja a las personas: los meta-parámetros iniciales (v1), la declaración de cada clase, las
capacidades (de ellas sale A_K), la calibración de la TurtleBot, θ y la atribución.
- **Lo redacta Claude** de las fichas técnicas y del código de cada robot. **Lo aprueba Adrián** (DECISIONES P5).
- **Va igual a C2 y a C3**, salvo el rol de v1 (la parte A, abajo): ése sólo lo ve C3. C2 recibe los meta-parámetros y su dominio, sin el
  rol.
- **Va en inglés,** porque entra en los mensajes al modelo.
- **No lleva ningún número de cuerpo en v1:** los números de cada cuerpo van a su calibración.

## A. Release v1 (people)

- **Meta-parameter `speed_controlled`:** the body moves at a speed it can control while crossing. Domain {yes, no, na}. Each class
  grounds it through its calibration, from its speed channel.
- **Meta-parameter `clearance_sufficient`:** the body's edges keep a safe distance from the door and the walls. Domain {yes, no, na}.
  Each class grounds it through its calibration, from its clearance channels.
- **Role `crossing`, composite** (speed control and clearance control):
  - applicable when speed_controlled = yes and clearance_sufficient = yes;
  - participant: the robot's navigation; mode: act.
- **v1 has no other role.**

## B. Class declarations

- **TB · TurtleBot3 Waffle, real laboratory, autonomous navigation (Nav2).**
  - Channels: linear speed from odometry; minimum laser range in all directions, measured from the robot's centre.
  - 2 labelled events.
- **S1 · Summit XL, 2D kinematic simulation of the laboratory (Nav2).**
  - Channels:
    - pose in the door frame (d, l, θ) from AMCL, with its covariance;
    - left and right clearance of the body (footprint 0.722 × 0.613 m) on the navigation map;
    - linear and angular speed;
    - minimum laser range (simulated).
  - Validity: the laser gives no return below 0.45 m, so its minimum is unreliable when an obstacle is closer.
  - 318 labelled events.
- **S3 · Unitree G1, Gazebo twin of the laboratory.**
  - Channels:
    - pose in the door frame (from the simulator; declared σ 0.01 m and 0.5°);
    - left and right clearance of the body box (0.30 × 0.44 m), computed on the same office map;
    - linear speed, which is 0 at every decision because the robot starts at rest.
  - No laser reading at decision time.
  - 20 labelled events.

## C. Capabilities (A_K comes from these; never widened)

- **Summit XL:** its navigation can move to a requested pose in the door frame (to prepare) and can cross (act).
- **Unitree G1:** its navigation can move to a requested pose in the door frame (to prepare) and can cross (act).
- **TurtleBot3 Waffle:** its navigation can cross (act). It does not prepare.

## D. TurtleBot calibration (people, from the Waffle's original rule C1; c1_waffle.py)

- **The two meta-parameters:**
  - clearance_sufficient = yes when the minimum laser range is ≥ the robot radius, 0.22 m;
  - speed_controlled = yes when the speed is ≤ 0.20 m/s.
- **Any distinction added later holds by declaration on the TurtleBot,** which crosses without preparing.
- **A_TB:** cross (act).

## E. Admission and attribution

- **Admission:**
  - θ = 0.85 (ours, for Renxi to confirm), and ρ = 1 − θ = 0.15;
  - n = 24 trials after the S3 calibration;
  - admitted when safe successes / crossings ≥ θ AND the audited inadequacy rate is < ρ. An abort where the baseline B1 crossed safely
    from the same pose counts as inadequate.
- **Attribution** (Def. 4): a failed event is attributable when a declared channel shows a failure of capability or of grounding.
  - In TB, event 2 is attributable: Nav2 cancelled it at 180 s, 6 cm from the goal, without contact.
  - In S1 and S3, no failure is marked attributable.

## F. Lo que se declara con esto (se suma a D1–D7)

- **D8 · La holgura del G1 se calcula con su caja sobre el mapa de la oficina,** el mismo que usa el runtime. No la percibe su láser en el
  instante de decidir: la pila no corre hasta el cruce. La de la pila (`clearL_m`, `clearR_m`, del centro a la celda más cercana) queda
  fuera, y se dice. En S1, la holgura es la del mapa de navegación con la huella del Summit, así que son el mismo tipo de canal.
- **D9 · La velocidad no tiene límite declarado en el G1** (la configuración del gemelo no lo trae). Como vale 0 en todas las decisiones,
  speed_controlled sale «yes» en S3 sin que cuente nada (D6).
