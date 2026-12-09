<script lang="ts">
    import type { Location } from '#lib/data/locations';
    import { getCategoryLabel, getCategoryIcon, formatDuration, formatCost, toSlug } from '#lib/data/locations';
    import { STATE_LIST } from '#lib/data/states';

    interface ItineraryStop {
        location: Location;
        reason: string;
        score: number;
        day: number;
    }

    interface SavedItinerary {
        id: number;
        state: string;
        query: string;
        stops: { name: string; day: number; reason: string }[];
        created_at: string;
    }

    let { stateCode, locations }: { stateCode: string; locations: Location[] } = $props();

    let panelOpen = $state(false);
    let view = $state<'generate' | 'saved'>('generate');
    let query = $state('');
    let loading = $state(false);
    let results = $state<ItineraryStop[]>([]);
    let hasSearched = $state(false);
    let saveStatus = $state<'idle' | 'saving' | 'saved' | 'error'>('idle');
    let savedList = $state<SavedItinerary[]>([]);
    let savedLoading = $state(false);

    function stateName(code: string) {
        return STATE_LIST.find(s => s.code === code)?.name ?? code;
    }

    async function autoSave(stops: ItineraryStop[]) {
        const token = typeof localStorage !== 'undefined' ? localStorage.getItem('tw_token') : null;
        if (!token) return;
        saveStatus = 'saving';
        try {
            await fetch('http://localhost:8000/api/itineraries', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
                body: JSON.stringify({
                    state: stateCode,
                    query,
                    stops: stops.map(r => ({ name: r.location.name, day: r.day, reason: r.reason }))
                })
            });
            saveStatus = 'saved';
        } catch {
            saveStatus = 'error';
        }
    }

    async function loadSaved() {
        const token = typeof localStorage !== 'undefined' ? localStorage.getItem('tw_token') : null;
        if (!token) return;
        savedLoading = true;
        try {
            const res = await fetch('http://localhost:8000/api/itineraries', {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            savedList = await res.json();
        } catch {
            savedList = [];
        } finally {
            savedLoading = false;
        }
    }

    async function deleteSaved(id: number) {
        const token = typeof localStorage !== 'undefined' ? localStorage.getItem('tw_token') : null;
        if (!token) return;
        try {
            await fetch(`http://localhost:8000/api/itineraries/${id}`, {
                method: 'DELETE',
                headers: { 'Authorization': `Bearer ${token}` }
            });
            savedList = savedList.filter(s => s.id !== id);
        } catch {}
    }

    function switchView(v: 'generate' | 'saved') {
        view = v;
        if (v === 'saved') loadSaved();
    }

    function scoreLocation(loc: Location, q: string): { score: number; reasons: string[] } {
        let score = 0;
        const reasons: string[] = [];

        const descLower = loc.description.toLowerCase();
        const tagsLower = loc.tags.toLowerCase();
        const catLower  = loc.category.toLowerCase();

        const words = q.split(/\s+/).filter(w => w.length > 2);
        for (const word of words) {
            if (descLower.includes(word)) { score += 3; reasons.push(`matches "${word}" in description`); }
            if (tagsLower.includes(word)) { score += 4; reasons.push(`tagged with "${word}"`); }
            if (catLower.includes(word))  { score += 5; reasons.push(`${loc.category} category match`); }
        }

        const wantsBudget    = q.includes('budget')   || q.includes('cheap')   || q.includes('free');
        const wantsHidden    = q.includes('hidden')   || q.includes('offbeat')  || q.includes('unique');
        const wantsQuick     = q.includes('quick')    || q.includes('short');
        const wantsAdventure = q.includes('adventure')|| q.includes('thrill');
        const wantsSpiritual = q.includes('spiritual')|| q.includes('temple')   || q.includes('peace');
        const wantsHeritage  = q.includes('heritage') || q.includes('history')  || q.includes('old');
        const wantsNature    = q.includes('nature')   || q.includes('scenic')   || q.includes('green');
        const wantsCulture   = q.includes('culture')  || q.includes('art')      || q.includes('craft');

        if (wantsBudget) {
            if (loc.average_cost === 0)        { score += 4; reasons.push('free entry'); }
            else if (loc.average_cost < 200)   { score += 2; reasons.push('low cost'); }
        }
        if (wantsHidden    && loc.hidden_gem)                 { score += 5; reasons.push('hidden gem — off the beaten path'); }
        if (wantsQuick     && loc.average_duration <= 2)      { score += 3; reasons.push(`only ${formatDuration(loc.average_duration)}`); }
        if (wantsAdventure && loc.category === 'adventure')   { score += 5; reasons.push('adventure experience'); }
        if (wantsSpiritual && loc.category === 'spiritual')   { score += 5; reasons.push('spiritual significance'); }
        if (wantsHeritage  && loc.category === 'heritage')    { score += 5; reasons.push('rich historical heritage'); }
        if (wantsNature    && loc.category === 'nature')      { score += 5; reasons.push('natural beauty'); }
        if (wantsCulture   && loc.category === 'cultural')    { score += 5; reasons.push('cultural experience'); }

        if (score === 0) {
            score = 1;
            reasons.push('general recommendation for this region');
        }

        return { score, reasons };
    }

    function mockItinerary() {
        loading = true;
        hasSearched = true;
        saveStatus = 'idle';

        setTimeout(() => {
            const q = query.toLowerCase();

            const scored = locations.map(loc => {
                const { score, reasons } = scoreLocation(loc, q);
                return { location: loc, score, reason: reasons.slice(0, 2).join('; '), day: 0 };
            });

            scored.sort((a, b) => b.score - a.score);
            const top = scored.slice(0, Math.min(5, scored.length));

            let currentDay = 1;
            let dayHours = 0;
            for (const stop of top) {
                if (dayHours + stop.location.average_duration > 10) {
                    currentDay++;
                    dayHours = 0;
                }
                stop.day = currentDay;
                dayHours += stop.location.average_duration;
            }

            results = top;
            loading = false;
            autoSave(top);
        }, 1200);
    }

    function handleSubmit(e: Event) {
        e.preventDefault();
        if (query.trim()) mockItinerary();
    }

    const totalDays = $derived(() => {
        if (results.length === 0) return 0;
        return Math.max(...results.map(r => r.day));
    });

    const totalCost = $derived(() => {
        return results.reduce((sum, r) => sum + r.location.average_cost, 0);
    });
</script>

<!-- floating trigger -->
{#if !panelOpen}
<button class="ai-trigger" onclick={() => panelOpen = true}>
    <span class="trigger-text">AI Itinerary</span>
    <span class="trigger-circle">
        <i class="fa-solid fa-wand-magic-sparkles"></i>
    </span>
</button>
{/if}

<!-- backdrop + panel -->
{#if panelOpen}
<div class="ai-backdrop" onclick={() => panelOpen = false} role="presentation"></div>
<div class="ai-panel">

    <!-- header -->
    <div class="panel-head">
        <div>
            <span class="head-label">Tripwise AI</span>
            <h3 class="head-title">Plan your <i>perfect trip</i></h3>
        </div>
        <button class="head-close" onclick={() => panelOpen = false} aria-label="Close panel">
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><line x1="1" y1="1" x2="13" y2="13"/><line x1="13" y1="1" x2="1" y2="13"/></svg>
        </button>
    </div>

    <!-- view tabs -->
    <div class="view-tabs">
        <button class="vtab" class:active={view === 'generate'} onclick={() => switchView('generate')}>Generate</button>
        <button class="vtab" class:active={view === 'saved'} onclick={() => switchView('saved')}>My Trips</button>
    </div>

    {#if view === 'generate'}
    <!-- input area -->
    <form class="panel-form" onsubmit={handleSubmit}>
        <textarea
            bind:value={query}
            placeholder="Describe your ideal trip — budget, interests, pace..."
            rows="3"
        ></textarea>

        <div class="quick-tags">
            <button type="button" class="tag" onclick={() => { query = 'budget-friendly heritage and culture trip'; mockItinerary(); }}>
                <i class="fa-solid fa-landmark"></i> Heritage
            </button>
            <button type="button" class="tag" onclick={() => { query = 'adventure and nature offbeat hidden gems'; mockItinerary(); }}>
                <i class="fa-solid fa-mountain-sun"></i> Adventure
            </button>
            <button type="button" class="tag" onclick={() => { query = 'spiritual peaceful temple pilgrimage'; mockItinerary(); }}>
                <i class="fa-solid fa-om"></i> Spiritual
            </button>
        </div>

        <!-- submit: butn-arrow style -->
        <button type="submit" class="submit-pill" disabled={!query.trim() || loading}>
            <span class="pill-text">
                {#if loading}Generating...{:else}Generate Itinerary{/if}
            </span>
            <span class="pill-circle">
                {#if loading}
                    <i class="fa-solid fa-spinner fa-spin"></i>
                {:else}
                    <i class="fa-solid fa-arrow-right"></i>
                {/if}
            </span>
        </button>
    </form>

    <!-- results -->
    {#if hasSearched && !loading}
        {#if results.length > 0}
        <div class="results">
            <!-- summary stats -->
            <div class="stats-row">
                <div class="stat-card">
                    <span class="stat-val">{totalDays()}</span>
                    <span class="stat-lbl">{totalDays() === 1 ? 'Day' : 'Days'}</span>
                </div>
                <div class="stat-card">
                    <span class="stat-val">{results.length}</span>
                    <span class="stat-lbl">Stops</span>
                </div>
                <div class="stat-card">
                    <span class="stat-val">{formatCost(totalCost())}</span>
                    <span class="stat-lbl">Est. Cost</span>
                </div>
            </div>
            {#if saveStatus === 'saving'}
                <div class="save-badge saving"><i class="fa-solid fa-spinner fa-spin"></i> Saving…</div>
            {:else if saveStatus === 'saved'}
                <div class="save-badge saved"><i class="fa-solid fa-check"></i> Saved to My Trips</div>
            {/if}

            <!-- timeline -->
            <div class="timeline">
                {#each results as stop, i}
                    {#if i === 0 || stop.day !== results[i - 1].day}
                        <div class="day-marker">Day {stop.day}</div>
                    {/if}
                    <a href="/tour_list/{stop.location.state}/{toSlug(stop.location.name)}" class="stop-card">
                        <div class="stop-icon">
                            <i class="{getCategoryIcon(stop.location.category)}"></i>
                        </div>
                        <div class="stop-body">
                            <div class="stop-top">
                                <span class="stop-name">{stop.location.name}</span>
                                <span class="stop-match">{Math.round(stop.score * 10)}%</span>
                            </div>
                            <div class="stop-reason">
                                <i class="fa-solid fa-lightbulb"></i>
                                {stop.reason}
                            </div>
                            <div class="stop-meta">
                                <span><i class="fa-regular fa-clock"></i> {formatDuration(stop.location.average_duration)}</span>
                                <span><i class="fa-solid fa-indian-rupee-sign"></i> {formatCost(stop.location.average_cost)}</span>
                                <span class="stop-cat">{getCategoryLabel(stop.location.category)}</span>
                            </div>
                        </div>
                    </a>
                {/each}
            </div>

            <!-- ML note -->
            <div class="ml-note">
                <i class="fa-solid fa-flask"></i>
                <span>Preview mode — keyword matching. The full ML backend uses sentence embeddings + geographic clustering for semantic understanding and optimal routing.</span>
            </div>
        </div>
        {:else}
            <div class="empty-state">
                <i class="fa-regular fa-compass"></i>
                <p>No matching locations found. Try different keywords.</p>
            </div>
        {/if}
    {/if}
    {:else}
    <!-- saved trips view -->
    <div class="results">
        {#if savedLoading}
            <div class="empty-state"><i class="fa-solid fa-spinner fa-spin"></i><p>Loading…</p></div>
        {:else if savedList.length === 0}
            <div class="empty-state">
                <i class="fa-regular fa-bookmark"></i>
                <p>No saved trips yet. Generate an itinerary and it will appear here.</p>
            </div>
        {:else}
            {#each savedList as trip}
            <div class="saved-card">
                <div class="saved-top">
                    <span class="saved-state">{stateName(trip.state)}</span>
                    <button class="saved-del" onclick={() => deleteSaved(trip.id)} aria-label="Delete">
                        <i class="fa-solid fa-trash-can"></i>
                    </button>
                </div>
                <div class="saved-query">{trip.query || 'No query'}</div>
                <div class="saved-meta">
                    <span><i class="fa-solid fa-map-pin"></i> {trip.stops.length} stops</span>
                    <span><i class="fa-regular fa-calendar"></i> {new Date(trip.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}</span>
                </div>
                <div class="saved-stops">
                    {#each trip.stops as stop}
                        <span class="saved-stop-name">{stop.name}</span>
                    {/each}
                </div>
            </div>
            {/each}
        {/if}
    </div>
    {/if}
</div>
{/if}

<style>
    /* ── Trigger button (butn-arrow style) ── */
    .ai-trigger {
        position: fixed;
        bottom: 32px; right: 32px;
        z-index: 90;
        height: 52px;
        padding: 0 8px 0 24px;
        display: inline-flex;
        align-items: center;
        gap: 14px;
        background: var(--clr-primary);
        border: none;
        border-radius: 50px;
        cursor: pointer;
        box-shadow: 0 8px 32px rgba(32,149,174,0.35);
        transition: transform 0.4s cubic-bezier(.22,1,.36,1),
                    box-shadow 0.4s cubic-bezier(.22,1,.36,1);
    }
    .ai-trigger:hover {
        transform: translateY(-3px);
        box-shadow: 0 14px 44px rgba(32,149,174,0.45);
    }
    .trigger-text {
        font-family: var(--font-primary);
        font-size: 15px;
        font-weight: var(--fw-regular);
        color: var(--clr-white);
        white-space: nowrap;
        line-height: 1;
    }
    .trigger-circle {
        width: 36px; height: 36px;
        border-radius: 50%;
        background: var(--clr-white);
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    .trigger-circle i {
        font-size: 13px;
        color: var(--clr-primary);
    }

    /* ── Backdrop ── */
    .ai-backdrop {
        position: fixed;
        inset: 0;
        background: rgba(15, 36, 84, 0.25);
        backdrop-filter: blur(4px);
        -webkit-backdrop-filter: blur(4px);
        z-index: 98;
        animation: fadeIn 0.3s ease;
    }
    @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }

    /* ── Panel ── */
    .ai-panel {
        position: fixed;
        top: 0; right: 0; bottom: 0;
        width: 460px;
        max-width: 100vw;
        background: var(--clr-bg-white);
        z-index: 99;
        overflow-y: auto;
        display: flex;
        flex-direction: column;
        animation: panelSlide 0.4s cubic-bezier(.22,1,.36,1);
    }
    @keyframes panelSlide {
        from { transform: translateX(100%); }
        to { transform: translateX(0); }
    }

    /* ── Panel header ── */
    .panel-head {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        padding: 32px 32px 0;
    }
    .head-label {
        font-family: var(--font-secondary);
        font-size: 13px;
        font-weight: var(--fw-medium);
        color: var(--clr-primary);
        text-transform: uppercase;
        letter-spacing: 3px;
        display: block;
        margin-bottom: 8px;
    }
    .head-title {
        font-family: var(--font-secondary);
        font-size: 32px;
        font-weight: var(--fw-medium);
        color: var(--clr-heading);
        line-height: 1em;
        letter-spacing: -1px;
        margin: 0;
    }
    .head-title i {
        color: var(--clr-primary);
        font-style: normal;
    }
    .head-close {
        background: none;
        border: 1px solid rgba(0,0,0,0.08);
        border-radius: 50%;
        width: 36px; height: 36px;
        display: flex;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        color: var(--clr-body);
        transition: border-color 0.2s, color 0.2s;
        flex-shrink: 0;
    }
    .head-close:hover {
        border-color: rgba(0,0,0,0.2);
        color: var(--clr-heading);
    }

    /* ── Form ── */
    .panel-form {
        padding: 28px 32px;
        border-bottom: 1px solid rgba(0,0,0,0.05);
    }
    .panel-form textarea {
        width: 100%;
        padding: 16px 18px;
        border: 1px solid rgba(0,0,0,0.08);
        border-radius: 20px;
        font-family: var(--font-primary);
        font-size: 15px;
        color: var(--clr-heading);
        background: var(--clr-bg-light);
        resize: none;
        outline: none;
        line-height: 1.6;
        transition: border-color 0.25s;
    }
    .panel-form textarea::placeholder { color: rgba(0,0,0,0.25); }
    .panel-form textarea:focus { border-color: var(--clr-primary); }

    /* quick tags */
    .quick-tags {
        display: flex;
        gap: 8px;
        flex-wrap: wrap;
        margin: 14px 0 18px;
    }
    .tag {
        padding: 7px 14px;
        border: 1px solid rgba(0,0,0,0.08);
        border-radius: 50px;
        background: none;
        cursor: pointer;
        font-family: var(--font-secondary);
        font-size: 13px;
        font-weight: var(--fw-medium);
        color: var(--clr-body);
        letter-spacing: 0.5px;
        display: inline-flex;
        align-items: center;
        gap: 6px;
        transition: all 0.25s;
    }
    .tag i { font-size: 11px; color: var(--clr-primary); }
    .tag:hover {
        border-color: var(--clr-primary);
        color: var(--clr-primary);
        background: rgba(32,149,174,0.04);
    }

    /* submit pill (butn-arrow pattern) */
    .submit-pill {
        width: 100%;
        height: 52px;
        padding: 0 8px 0 0;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 12px;
        background: var(--clr-primary);
        border: none;
        border-radius: 50px;
        cursor: pointer;
        transition: opacity 0.2s;
    }
    .submit-pill:disabled { opacity: 0.45; cursor: not-allowed; }
    .pill-text {
        font-family: var(--font-primary);
        font-size: 15px;
        font-weight: var(--fw-regular);
        color: var(--clr-white);
        white-space: nowrap;
    }
    .pill-circle {
        width: 36px; height: 36px;
        border-radius: 50%;
        background: var(--clr-white);
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    .pill-circle i {
        font-size: 13px;
        color: var(--clr-primary);
    }

    /* ── Results ── */
    .results {
        padding: 28px 32px;
        flex: 1;
    }

    /* stats row */
    .stats-row {
        display: flex;
        gap: 10px;
        margin-bottom: 28px;
    }
    .stat-card {
        flex: 1;
        background: var(--clr-bg-light);
        border-radius: 16px;
        padding: 16px 12px;
        text-align: center;
    }
    .stat-val {
        display: block;
        font-family: var(--font-secondary);
        font-size: 24px;
        font-weight: var(--fw-semi-bold);
        color: var(--clr-heading);
        line-height: 1;
    }
    .stat-lbl {
        display: block;
        font-family: var(--font-secondary);
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 2px;
        color: var(--clr-body);
        margin-top: 6px;
    }

    /* timeline */
    .timeline { position: relative; }

    .day-marker {
        font-family: var(--font-secondary);
        font-size: 13px;
        font-weight: var(--fw-medium);
        text-transform: uppercase;
        letter-spacing: 3px;
        color: var(--clr-primary);
        padding: 6px 0;
        margin-top: 20px;
    }
    .day-marker:first-child { margin-top: 0; }

    .stop-card {
        display: flex;
        gap: 14px;
        padding: 16px;
        margin-top: 8px;
        background: var(--clr-bg-light);
        border-radius: 16px;
        text-decoration: none;
        transition: transform 0.3s cubic-bezier(.22,1,.36,1),
                    box-shadow 0.3s cubic-bezier(.22,1,.36,1);
    }
    .stop-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 24px rgba(15,36,84,0.08);
    }

    .stop-icon {
        width: 40px; height: 40px;
        border-radius: 50%;
        background: var(--clr-white);
        border: 1px solid rgba(0,0,0,0.04);
        display: flex;
        align-items: center;
        justify-content: center;
        color: var(--clr-primary);
        font-size: 14px;
        flex-shrink: 0;
    }
    .stop-body { flex: 1; min-width: 0; }

    .stop-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        margin-bottom: 5px;
    }
    .stop-name {
        font-family: var(--font-secondary);
        font-size: 17px;
        font-weight: var(--fw-medium);
        color: var(--clr-heading);
        line-height: 1.2;
    }
    .stop-match {
        font-family: var(--font-secondary);
        font-size: 12px;
        font-weight: var(--fw-semi-bold);
        color: var(--clr-primary);
        background: rgba(32,149,174,0.1);
        padding: 3px 10px;
        border-radius: 50px;
        white-space: nowrap;
        line-height: 1;
    }

    .stop-reason {
        font-size: 13px;
        color: var(--clr-body);
        display: flex;
        align-items: flex-start;
        gap: 6px;
        margin-bottom: 8px;
        line-height: 1.5;
    }
    .stop-reason i { color: #d4a017; font-size: 10px; margin-top: 4px; flex-shrink: 0; }

    .stop-meta {
        display: flex;
        gap: 14px;
        font-size: 12px;
        color: var(--clr-body);
        align-items: center;
    }
    .stop-meta i { color: var(--clr-primary); font-size: 11px; }
    .stop-cat {
        margin-left: auto;
        font-family: var(--font-secondary);
        font-size: 11px;
        font-weight: var(--fw-medium);
        text-transform: uppercase;
        letter-spacing: 1px;
        color: var(--clr-primary);
    }

    /* ML note */
    .ml-note {
        margin-top: 24px;
        padding: 16px 18px;
        border-radius: 16px;
        background: rgba(32,149,174,0.04);
        border: 1px solid rgba(32,149,174,0.1);
        display: flex;
        gap: 12px;
        align-items: flex-start;
    }
    .ml-note i { color: var(--clr-primary); margin-top: 3px; flex-shrink: 0; font-size: 14px; }
    .ml-note span {
        font-size: 13px;
        color: var(--clr-body);
        line-height: 1.6;
    }

    /* empty state */
    .empty-state {
        padding: 48px 32px;
        text-align: center;
        color: var(--clr-body);
    }
    .empty-state i {
        font-size: 32px;
        color: rgba(32,149,174,0.3);
        margin-bottom: 16px;
        display: block;
    }
    .empty-state p { margin: 0; font-size: 15px; }

    /* ── View tabs ── */
    .view-tabs {
        display: flex;
        gap: 4px;
        padding: 16px 32px 0;
    }
    .vtab {
        flex: 1;
        padding: 8px 0;
        background: none;
        border: 1px solid rgba(0,0,0,0.08);
        border-radius: 50px;
        font-family: var(--font-secondary);
        font-size: 13px;
        font-weight: var(--fw-medium);
        color: var(--clr-body);
        cursor: pointer;
        transition: all 0.2s;
    }
    .vtab.active {
        background: var(--clr-primary);
        border-color: var(--clr-primary);
        color: var(--clr-white);
    }

    /* ── Save badge ── */
    .save-badge {
        display: flex;
        align-items: center;
        gap: 7px;
        font-size: 13px;
        margin-bottom: 20px;
        padding: 8px 14px;
        border-radius: 50px;
        width: fit-content;
    }
    .save-badge.saving { background: rgba(0,0,0,0.04); color: var(--clr-body); }
    .save-badge.saved  { background: rgba(32,149,174,0.1); color: var(--clr-primary); }

    /* ── Saved cards ── */
    .saved-card {
        background: var(--clr-bg-light);
        border-radius: 16px;
        padding: 16px;
        margin-bottom: 12px;
    }
    .saved-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 6px;
    }
    .saved-state {
        font-family: var(--font-secondary);
        font-size: 15px;
        font-weight: var(--fw-semi-bold);
        color: var(--clr-heading);
    }
    .saved-del {
        background: none;
        border: none;
        cursor: pointer;
        color: rgba(0,0,0,0.25);
        font-size: 13px;
        padding: 4px;
        transition: color 0.2s;
    }
    .saved-del:hover { color: #e05; }
    .saved-query {
        font-size: 14px;
        color: var(--clr-body);
        margin-bottom: 8px;
        line-height: 1.4;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .saved-meta {
        display: flex;
        gap: 14px;
        font-size: 12px;
        color: var(--clr-body);
        margin-bottom: 10px;
    }
    .saved-meta i { color: var(--clr-primary); font-size: 11px; }
    .saved-stops {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
    }
    .saved-stop-name {
        font-size: 12px;
        background: var(--clr-white);
        border-radius: 50px;
        padding: 3px 10px;
        color: var(--clr-heading);
        font-family: var(--font-secondary);
    }

    /* ── Mobile ── */
    @media (max-width: 520px) {
        .ai-panel { width: 100vw; }
        .panel-head { padding: 24px 20px 0; }
        .panel-form { padding: 20px; }
        .results { padding: 20px; }
    }
</style>
