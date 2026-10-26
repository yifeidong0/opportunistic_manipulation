<svg viewBox="0 0 1000 330" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Pipeline: teacher reference, four planner modules, student policy, similarity evaluation">
<style>
.bx{fill:var(--card);stroke:var(--line);stroke-width:1.2}.hd{font:600 13px var(--ff-b);fill:var(--fg)}.tx{font:11.5px var(--ff-b);fill:var(--fg2)}
.mod{fill:var(--card);stroke:var(--accent);stroke-width:1.6}.ar{stroke:var(--fg2);stroke-width:1.4;fill:none;marker-end:url(#ah)}.ev{fill:none;stroke:var(--accent);stroke-width:1.2;stroke-dasharray:5 4}
.ah{fill:var(--fg2)}.num{font:600 12px var(--ff-m);fill:var(--accent)}
</style>
<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" class="ah"/></marker></defs>
<rect class="bx" x="8" y="22" width="132" height="150" rx="6"/>
<text class="hd" x="18" y="44">Teacher</text>
<text class="tx" x="18" y="64">DexCanvas: object pose,</text><text class="tx" x="18" y="79">finger contacts + forces</text>
<text class="tx" x="18" y="101">human video: tracked</text><text class="tx" x="18" y="116">ball rotation (no forces)</text>
<text class="tx" x="18" y="138">retargeted: yaw θ,</text><text class="tx" x="18" y="153">start position</text>
<rect class="bx" x="158" y="22" width="138" height="150" rx="6"/>
<text class="hd" x="168" y="44">Reference</text>
<text class="tx" x="168" y="66">V object pose trajectory</text>
<text class="tx" x="168" y="88">M mode per frame: support</text><text class="tx" x="168" y="103">state, manipulator on/off,</text><text class="tx" x="168" y="118">rotation class</text>
<text class="tx" x="168" y="140">W manipulator wrench</text><text class="tx" x="168" y="155">(hand, or Newton–Euler)</text>
<rect class="mod" x="316" y="22" width="132" height="150" rx="6"/>
<text class="num" x="326" y="44">1</text><text class="hd" x="340" y="44">Contact atlas</text>
<text class="tx" x="326" y="66">mesh → k-means patches</text><text class="tx" x="326" y="81">c_i = (p_i, n_i, T_i)</text>
<text class="tx" x="326" y="103">effector faces</text><text class="tx" x="326" y="118">e = (e_p, e_n): jaw,</text><text class="tx" x="326" y="133">grasp pairs, tools</text>
<text class="tx" x="326" y="155">no box parameters</text>
<rect class="mod" x="466" y="22" width="150" height="150" rx="6"/>
<text class="num" x="476" y="44">2</text><text class="hd" x="490" y="44">Feasibility per keyframe</text>
<text class="tx" x="476" y="66">env. contacts from the mesh</text><text class="tx" x="476" y="81">at the reference pose</text>
<text class="tx" x="476" y="103">stick / slide / separate from</text><text class="tx" x="476" y="118">the reference velocity</text>
<text class="tx" x="476" y="140">wrench LP + drive condition</text><text class="tx" x="476" y="155">+ reach and collision check</text>
<rect class="mod" x="634" y="22" width="140" height="150" rx="6"/>
<text class="num" x="644" y="44">3</text><text class="hd" x="658" y="44">Contact sequence</text>
<text class="tx" x="644" y="66">Viterbi over keyframes:</text><text class="tx" x="644" y="81">none | push(patch, face)</text><text class="tx" x="644" y="96">| grasp(pair)</text>
<text class="tx" x="644" y="118">switch only where the</text><text class="tx" x="644" y="133">object rests on its own</text>
<text class="tx" x="644" y="155">top-B diverse sequences</text>
<rect class="mod" x="792" y="22" width="122" height="150" rx="6"/>
<text class="num" x="802" y="44">4</text><text class="hd" x="816" y="44">CEM in PhysX</text>
<text class="tx" x="802" y="66">per segment: u, v on</text><text class="tx" x="802" y="81">the surface, push tilt,</text><text class="tx" x="802" y="96">depth, wrist roll</text>
<text class="tx" x="802" y="118">global: time scale,</text><text class="tx" x="802" y="133">look-ahead, feedback</text>
<text class="tx" x="802" y="155">cost: follow the teacher</text>
<rect class="bx" x="930" y="62" width="64" height="70" rx="6"/>
<text class="hd" x="939" y="92">Student</text><text class="hd" x="943" y="110">policy</text>
<path class="ar" d="M140 97 H156"/><path class="ar" d="M296 97 H314"/><path class="ar" d="M448 97 H464"/><path class="ar" d="M616 97 H632"/><path class="ar" d="M774 97 H790"/><path class="ar" d="M914 97 H928"/>
<rect class="bx" x="158" y="222" width="836" height="92" rx="6"/>
<text class="hd" x="172" y="246">Evaluation: does the student's object do what the teacher's object did?</text>
<text class="tx" x="172" y="268">V  DTW-aligned pose error (cm, deg) and final pose error → tracking success (mean ≤ 3 cm and 20°, final ≤ 3 cm and 15°)</text>
<text class="tx" x="172" y="286">M  fraction of aligned frames with the same support state, manipulator contact and rotation class</text>
<text class="tx" x="172" y="304">W  cosine of manipulator force and torque (teacher hand vs student robot + fixtures), frame by frame</text>
<path class="ev" d="M962 132 V222"/><path class="ev" d="M227 172 V222"/>
<text class="tx" x="466" y="196">the screen also picks the retargeting yaw θ and which side of the motion the fixture faces</text>
</svg>
