<svg viewBox="0 0 980 250" width="100%" role="img" aria-label="CRT pipeline: oracle MANO teacher, contact-state abstraction, four student planning stages" style="max-width:980px;font-family:inherit">
<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="currentColor"/></marker></defs>
<g fill="none" stroke="currentColor" stroke-width="1.4">
<rect x="10" y="20" width="200" height="88" rx="8"/><rect x="10" y="140" width="200" height="88" rx="8"/>
<rect x="270" y="20" width="160" height="88" rx="8"/><rect x="460" y="20" width="160" height="88" rx="8"/>
<rect x="650" y="20" width="160" height="88" rx="8"/><rect x="820" y="20" width="150" height="88" rx="8"/>
<rect x="270" y="140" width="700" height="88" rx="8" stroke-dasharray="5 4"/>
<path d="M110 108 L110 140" marker-end="url(#ar)"/><path d="M210 64 L268 64" marker-end="url(#ar)"/><path d="M430 64 L458 64" marker-end="url(#ar)"/>
<path d="M620 64 L648 64" marker-end="url(#ar)"/><path d="M810 64 L818 64" marker-end="url(#ar)"/>
<path d="M210 184 L268 184" marker-end="url(#ar)"/>
</g>
<g fill="currentColor" font-size="13">
<text x="20" y="42" font-weight="700">Oracle teacher (MANO hand)</text><text x="20" y="62">scripted contact-mode program,</text><text x="20" y="80">CEM in physics (noisy starts),</text><text x="20" y="98">DexCanvas finger postures</text>
<text x="20" y="162" font-weight="700">Contact-state abstraction</text><text x="20" y="182">M_t = (contacts, stick/slide/roll,</text><text x="20" y="200">support/drive/pivot/guide);</text><text x="20" y="218">phases, resting subgoals, path</text>
<text x="280" y="42" font-weight="700">1 Transition search</text><text x="280" y="62">resting states linked by</text><text x="280" y="80">tip / slide / climb / carry</text><text x="280" y="98">until the goal holds</text>
<text x="470" y="42" font-weight="700">2 Role allocation</text><text x="470" y="62">wrench LP + geometry:</text><text x="470" y="80">robot = drive; table and</text><text x="470" y="98">fixtures = support / pivot</text>
<text x="660" y="42" font-weight="700">3 Transition check</text><text x="660" y="62">each mode switch run alone</text><text x="660" y="80">in physics from its resting</text><text x="660" y="98">start (short rollout)</text>
<text x="830" y="42" font-weight="700">4 Refinement</text><text x="830" y="62">CEM on full rollouts,</text><text x="830" y="80">J = goal + risk</text><text x="830" y="98">(+ teacher terms)</text>
<text x="280" y="162" font-weight="700">What the teacher can contribute (the information arms)</text>
<text x="280" y="184">roles: rank sequences by the teacher's contact episodes, + 0.5 J_contact · subgoals: rank by the teacher's resting states</text>
<text x="280" y="206">trajectory: + 0.3 J_ref (DTW to the teacher's object path) and the teacher's path in a reserved candidate slot · goal only: none</text>
</g>
</svg>
