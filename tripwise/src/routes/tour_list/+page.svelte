<script lang="ts">
    import { onMount } from 'svelte';
    import { page } from '$app/state';
    import { goto } from '$app/navigation';
    import Lenis from '@studio-freight/lenis';
    import { getLocationsByState, getCategoryLabel, getCategoryIcon, formatDuration, formatCost, toSlug } from '#lib/data/locations';
    import type { Location } from '#lib/data/locations';
    import { STATES } from '#lib/data/states';
    import { setItinerary, getItinerary, addStop, removeStop, moveStop, isInItinerary, clearItinerary } from '#lib/stores/itinerary.svelte';
    import type { ItineraryStop } from '#lib/stores/itinerary.svelte';

    const stateCode = $derived(page.url.searchParams.get('state') || 'rj');
    const stateInfo = $derived(STATES[stateCode]);
    const allLocations = $derived(getLocationsByState(stateCode));

    let activeFilter = $state('all');

    const categories = $derived(() => {
        const cats = new Set(allLocations.map(l => l.category));
        return ['all', ...Array.from(cats)];
    });

    const filteredLocations = $derived(() => {
        if (activeFilter === 'all') return allLocations;
        return allLocations.filter(l => l.category === activeFilter);
    });

    // ── AI Itinerary state ──
    let query = $state('');
    let startDate = $state('');
    let numDays = $state(3);
    let loading = $state(false);
    let results = $state<ItineraryStop[]>([]);
    let hasSearched = $state(false);
    let showResults = $state(false);
    let dragIdx = $state<number | null>(null);

    const itinerary = $derived(getItinerary());
    const itinCount = $derived(itinerary ? itinerary.stops.length : 0);

    let lenisInstance: Lenis | null = null;

    $effect(() => {
        if (showResults && hasSearched && !loading) {
            document.body.style.overflow = 'hidden';
            lenisInstance?.stop();
        } else {
            document.body.style.overflow = '';
            lenisInstance?.start();
        }
    });

    const API_BASE = 'http://localhost:8000';

    interface ApiStop {
        name: string;
        score: number;
        reason: string;
        detail: string;
        day: number;
        day_label: string;
        arrive: string;
        depart: string;
        travel_km: number;
        travel_min: number;
        warning: string;
    }

    function mapApiStops(apiStops: ApiStop[], locMap: Map<string, Location>): ItineraryStop[] {
        return apiStops
            .map((s) => {
                const location = locMap.get(s.name);
                if (!location) return null;
                return {
                    location,
                    score: s.score,
                    reason: s.reason,
                    detail: s.detail,
                    day: s.day,
                    day_label: s.day_label,
                    arrive: s.arrive,
                    depart: s.depart,
                    travel_km: s.travel_km,
                    travel_min: s.travel_min,
                    warning: s.warning,
                };
            })
            .filter(Boolean) as ItineraryStop[];
    }

    let rescheduling = $state(false);
    let optimizing = $state(false);

    async function optimizeRoute() {
        const it = getItinerary();
        if (!it || it.stops.length < 2) return;
        optimizing = true;
        try {
            const res = await fetch(`${API_BASE}/api/optimize`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    names: it.stops.map(s => s.location.name),
                    state: stateCode,
                    query: it.query || '',
                    start_date: it.start_date || startDate || null,
                }),
            });
            const data = await res.json();
            const locMap = new Map(allLocations.map(l => [l.name, l]));
            const stops = mapApiStops(data.stops, locMap);
            setItinerary({ ...it, stops, total_distance_km: data.total_distance_km, total_travel_hrs: data.total_travel_hrs });
            results = getItinerary()!.stops;
        } catch {}
        finally { optimizing = false; }
    }

    async function rescheduleStops() {
        const it = getItinerary();
        if (!it || it.stops.length < 2) return;
        rescheduling = true;
        try {
            const res = await fetch(`${API_BASE}/api/reschedule`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    names: it.stops.map(s => s.location.name),
                    state: stateCode,
                    start_date: it.start_date || startDate || null,
                }),
            });
            const data = await res.json();
            const locMap = new Map(it.stops.map(s => [s.location.name, s]));
            for (const updated of data.stops) {
                const orig = locMap.get(updated.name);
                if (orig) {
                    orig.day        = updated.day;
                    orig.day_label  = updated.day_label;
                    orig.arrive     = updated.arrive;
                    orig.depart     = updated.depart;
                    orig.travel_km  = updated.travel_km;
                    orig.travel_min = updated.travel_min;
                    orig.warning    = updated.warning;
                }
            }
            it.total_distance_km = data.total_distance_km;
            it.total_travel_hrs  = data.total_travel_hrs;
            setItinerary({ ...it, stops: [...it.stops] });
            results = getItinerary()!.stops;
        } catch {}
        finally { rescheduling = false; }
    }

    async function generateItinerary() {
        loading = true;
        hasSearched = true;
        showResults = true;

        try {
            const res = await fetch(`${API_BASE}/api/itinerary`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    query,
                    state: stateCode,
                    start_date: startDate || null,
                    num_days: numDays,
                }),
            });
            const data = await res.json();

            const locMap = new Map(allLocations.map(l => [l.name, l]));
            const stops = mapApiStops(data.stops, locMap);

            results = stops;
            setItinerary({
                stateCode,
                query,
                stops,
                total_distance_km: data.total_distance_km,
                total_travel_hrs: data.total_travel_hrs,
                start_date: startDate || undefined,
            });
        } catch {
            results = [];
        } finally {
            loading = false;
        }
    }

    function handleSubmit(e: Event) {
        e.preventDefault();
        if (query.trim()) generateItinerary();
    }

    function viewItinerary() {
        if (!itinerary || itinerary.stops.length === 0) return;
        results = itinerary.stops;
        hasSearched = true;
        showResults = true;
    }

    const totalDays = $derived(() => {
        if (results.length === 0) return 0;
        return Math.max(...results.map(r => r.day));
    });
    const totalCost = $derived(() => {
        return results.reduce((sum, r) => sum + r.location.average_cost, 0);
    });

    function trapScroll(node: HTMLElement) {
        function stop(e: Event) {
            e.stopImmediatePropagation();
        }
        window.addEventListener('wheel', stop, { capture: true });
        window.addEventListener('touchmove', stop, { capture: true });
        return {
            destroy() {
                window.removeEventListener('wheel', stop, { capture: true });
                window.removeEventListener('touchmove', stop, { capture: true });
            }
        };
    }

    // ── Parallax / scroll ──
    let pyMap = new Map<HTMLImageElement, number>();

    function getParallaxY(container: HTMLElement): number {
        const rect = container.getBoundingClientRect();
        const wh = window.innerHeight;
        const ch = container.offsetHeight;
        const progress = 1 - (rect.top + ch) / (wh + ch);
        const p = Math.max(0, Math.min(1, progress));
        return -(p * 100);
    }

    function applyParallax() {
        document.querySelectorAll<HTMLElement>('.tour-card .tour-media').forEach((container) => {
            const img = container.querySelector<HTMLImageElement>('img');
            if (!img) return;
            const py = getParallaxY(container);
            pyMap.set(img, py);
            if (!(img as any)._hovering) {
                img.style.transition = 'none';
                img.style.transform = `translateY(${py}px)`;
            }
        });
    }

    onMount(() => {
        const lenis = lenisInstance = new Lenis({
            duration: 1.4,
            easing: (t: number) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
            smoothWheel: true,
        });

        function raf(time: number) { lenis.raf(time); requestAnimationFrame(raf); }
        requestAnimationFrame(raf);
        lenis.on('scroll', () => applyParallax());
        applyParallax();

        const revealObserver = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('visible');
                    revealObserver.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12 });

        document.querySelectorAll('.tours-items .tour-card').forEach((item, i) => {
            (item as HTMLElement).style.animationDelay = `${i * 0.15}s`;
            revealObserver.observe(item);
        });

        document.querySelectorAll<HTMLElement>('.tours-items .tour-card').forEach((item) => {
            const img = item.querySelector<HTMLImageElement>('.tour-media img');
            if (!img) return;
            item.addEventListener('mouseenter', () => {
                const py = pyMap.get(img) || 0;
                (img as any)._hovering = true;
                img.style.transition = 'transform 0.5s ease';
                img.style.transform = `translateY(${py}px) scale(1.05)`;
            });
            item.addEventListener('mouseleave', () => {
                const py = pyMap.get(img) || 0;
                img.style.transition = 'transform 0.5s ease';
                img.style.transform = `translateY(${py}px) scale(1)`;
                setTimeout(() => { (img as any)._hovering = false; img.style.transition = 'none'; }, 500);
            });
        });

        return () => lenis.destroy();
    });
</script>

<svelte:head>
    <title>Tripwise AI - {stateInfo?.name || 'Tour List'}</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/bootstrap/5.2.0/css/bootstrap-grid.min.css">
</svelte:head>

<section class="tours-section">
    <div class="container">
        <div class="row justify-content-between">

            <!-- left: sticky column with AI planner -->
            <div class="col-lg-4">
                <div class="tours-left">
                    <a href="/destinations" class="back-link">
                        <i class="fa-solid fa-arrow-left"></i>
                        All Destinations
                    </a>

                    <span class="section-subtitle">{stateInfo?.name}, India</span>
                    <h2 class="section-title">Plan your <i>perfect trip</i></h2>
                    <p class="section-desc">Describe what you're looking for and our AI will build a custom itinerary from {allLocations.length} curated locations.</p>

                    <!-- AI planner card -->
                    <div class="planner-card">
                        <form class="ai-form" onsubmit={handleSubmit}>
                            <textarea
                                bind:value={query}
                                placeholder="e.g. I want a budget trip focused on heritage sites and hidden gems..."
                                rows="3"
                            ></textarea>

                            <div class="quick-tags">
                                <button type="button" class="qtag" onclick={() => query = 'budget-friendly heritage and culture trip'}>
                                    <i class="fa-solid fa-landmark"></i> Heritage
                                </button>
                                <button type="button" class="qtag" onclick={() => query = 'adventure and nature offbeat hidden gems'}>
                                    <i class="fa-solid fa-mountain-sun"></i> Adventure
                                </button>
                                <button type="button" class="qtag" onclick={() => query = 'spiritual peaceful temple pilgrimage'}>
                                    <i class="fa-solid fa-om"></i> Spiritual
                                </button>
                            </div>

                            <div class="trip-row">
                                <button type="button" class="date-pill" onclick={() => document.getElementById('start-date')?.showPicker()}>
                                    <div class="date-icon">
                                        <i class="fa-regular fa-calendar"></i>
                                    </div>
                                    <div class="date-fields">
                                        <small>Start date</small>
                                        <span class="date-display">{startDate ? new Date(startDate + 'T00:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : 'Pick a date'}</span>
                                    </div>
                                    <input type="date" id="start-date" class="date-hidden" bind:value={startDate} min={new Date().toISOString().split('T')[0]} tabindex={-1} />
                                </button>

                                <div class="days-pill">
                                    <div class="date-icon">
                                        <i class="fa-solid fa-moon"></i>
                                    </div>
                                    <div class="date-fields">
                                        <small>Duration</small>
                                        <select bind:value={numDays}>
                                            {#each [1,2,3,4,5,6,7] as d}
                                                <option value={d}>{d} {d === 1 ? 'day' : 'days'}</option>
                                            {/each}
                                        </select>
                                    </div>
                                </div>
                            </div>

                            <button type="submit" class="butn-arrow" disabled={!query.trim() || !startDate || loading}>
                                <span class="btn-text">
                                    {#if loading}Generating...{:else}Generate Itinerary{/if}
                                </span>
                                <span class="arrow-wrap">
                                    <span class="arrow-inner">
                                        {#if loading}
                                            <span class="arr"><i class="fa-solid fa-spinner fa-spin"></i></span>
                                            <span class="arr"><i class="fa-solid fa-spinner fa-spin"></i></span>
                                        {:else}
                                            <span class="arr">
                                                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#0f2454" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
                                            </span>
                                            <span class="arr">
                                                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#0f2454" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
                                            </span>
                                        {/if}
                                    </span>
                                </span>
                            </button>
                        </form>

                        {#if itinCount > 0}
                        <div class="itin-cta">
                            <p class="itin-cta-text"><strong>{itinCount} {itinCount === 1 ? 'stop' : 'stops'}</strong> in your itinerary. <button class="itin-cta-link" onclick={viewItinerary}>View &rarr;</button> <button class="itin-cta-clear" onclick={() => clearItinerary()}>Clear</button></p>
                        </div>
                        {/if}
                    </div>

                    <!-- divider before filters -->
                    <div class="left-divider"></div>

                    <!-- browse filters -->
                    <span class="browse-label">Or browse manually</span>
                    <div class="filter-pills">
                        {#each categories() as cat}
                            <button
                                class="pill"
                                class:active={activeFilter === cat}
                                onclick={() => activeFilter = cat}
                            >
                                {#if cat !== 'all'}
                                    <i class="fa-solid {getCategoryIcon(cat)}"></i>
                                {/if}
                                {cat === 'all' ? 'All' : getCategoryLabel(cat)}
                            </button>
                        {/each}
                    </div>
                </div>
            </div>

            <!-- right: tour cards -->
            <div class="col-lg-7 offset-lg-1">
                <div class="tours-items">
                    {#each filteredLocations() as location, i}
                        <a href="/tour_list/{location.state}/{toSlug(location.name)}" class="tour-card">
                            <div class="tour-media">
                                <img src={stateInfo?.image} alt={location.name}>
                                <div class="clicko">
                                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/></svg>
                                </div>
                                {#if location.hidden_gem}
                                    <div class="gem-badge">
                                        <i class="fa-solid fa-gem"></i>
                                        Hidden Gem
                                    </div>
                                {/if}
                                <button
                                    class="add-itin-btn"
                                    class:added={isInItinerary(location)}
                                    onclick={(e) => { e.preventDefault(); e.stopPropagation(); isInItinerary(location) ? removeStop(itinerary!.stops.findIndex(s => s.location.name === location.name)) : addStop(location); }}
                                    title={isInItinerary(location) ? 'Remove from itinerary' : 'Add to itinerary'}
                                >
                                    <svg class="ico-plus" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
                                    <svg class="ico-check" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>
                                    <svg class="ico-cross" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                                </button>
                            </div>
                            <div class="tour-content">
                                <div class="tour-header">
                                    <div class="tour-location">
                                        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>
                                        <span>{stateInfo?.name}, India</span>
                                    </div>
                                    <h4 class="tour-title">{location.name}</h4>
                                </div>
                                <div class="tour-info">
                                    <div class="tour-duration">
                                        <div class="tour-icon">
                                            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                                        </div>
                                        <div class="tour-meta">
                                            <small>Duration</small>
                                            <span>{formatDuration(location.average_duration)}</span>
                                        </div>
                                    </div>
                                </div>
                                <div class="tour-price-wrap">
                                    <div class="tour-cat">
                                        <i class="fa-solid {getCategoryIcon(location.category)}"></i>
                                        {getCategoryLabel(location.category)}
                                    </div>
                                    <div class="tour-price">{formatCost(location.average_cost)} <span>/ person</span></div>
                                </div>
                            </div>
                        </a>
                    {/each}

                    {#if filteredLocations().length === 0}
                        <div class="empty-state">
                            <i class="fa-regular fa-compass"></i>
                            <p>No locations found for this filter.</p>
                        </div>
                    {/if}
                </div>
            </div>

        </div>
    </div>
</section>

<!-- Itinerary overlay -->
{#if showResults && hasSearched && !loading}
<div class="ov-wrapper" use:trapScroll>
<div class="ov-backdrop" onclick={() => showResults = false} role="presentation"></div>
<div class="ov-scroll" onclick={() => showResults = false} role="presentation">
<div class="ov-panel" onclick={(e) => e.stopPropagation()}>

    <div class="ov-head">
        <div>
            <span class="section-subtitle">{stateInfo?.name}</span>
            <h2 class="section-title">Your <i>itinerary</i></h2>
            <p class="section-desc">
                {results.length} {results.length === 1 ? 'stop' : 'stops'} · {totalDays()} {totalDays() === 1 ? 'day' : 'days'} · {formatCost(totalCost())} estimated cost{#if itinerary?.total_distance_km} · {Math.round(itinerary.total_distance_km)} km total · {Math.round((itinerary.total_travel_hrs ?? 0) * 60)} min travel{/if}
                {#if rescheduling || optimizing}<span class="ov-recalc"><i class="fa-solid fa-spinner fa-spin"></i> {optimizing ? 'optimizing route' : 'recalculating route'}</span>{/if}
            </p>
            {#if results.length >= 2}
                <button class="ov-optimize" onclick={optimizeRoute} disabled={optimizing || rescheduling}>
                    <i class="fa-solid {optimizing ? 'fa-spinner fa-spin' : 'fa-route'}"></i>
                    {optimizing ? 'Optimizing...' : 'Optimize route'}
                </button>
            {/if}
        </div>
        <button class="ov-close" onclick={() => showResults = false} aria-label="Close">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
    </div>

    {#if results.length > 0}
        <div class="ov-list">
        {#each results as stop, i}
            {#if i === 0 || stop.day !== results[i - 1].day}
                <span class="ov-day">Day {stop.day}{#if stop.day_label} · {stop.day_label}{/if}</span>
            {/if}
            {#if stop.travel_km && stop.travel_km > 0}
                <div class="ov-travel">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                    {Math.round(stop.travel_km)} km · {stop.travel_min} min drive
                </div>
            {/if}
            <div
                class="ov-row"
                draggable="true"
                ondragstart={(e) => { dragIdx = i; e.dataTransfer!.effectAllowed = 'move'; (e.currentTarget as HTMLElement).classList.add('dragging'); }}
                ondragend={(e) => { dragIdx = null; (e.currentTarget as HTMLElement).classList.remove('dragging'); }}
                ondragover={(e) => { e.preventDefault(); e.dataTransfer!.dropEffect = 'move'; }}
                ondragenter={(e) => { e.preventDefault(); if (dragIdx !== null && dragIdx !== i) { (e.currentTarget as HTMLElement).classList.add('drag-over'); } }}
                ondragleave={(e) => { (e.currentTarget as HTMLElement).classList.remove('drag-over'); }}
                ondrop={(e) => { e.preventDefault(); (e.currentTarget as HTMLElement).classList.remove('drag-over'); if (dragIdx !== null && dragIdx !== i) { moveStop(dragIdx, i); results = getItinerary()!.stops; dragIdx = null; rescheduleStops(); } }}
            >
                <div class="ov-grip" aria-label="Drag to reorder">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="9" cy="6" r="1.5"/><circle cx="15" cy="6" r="1.5"/><circle cx="9" cy="12" r="1.5"/><circle cx="15" cy="12" r="1.5"/><circle cx="9" cy="18" r="1.5"/><circle cx="15" cy="18" r="1.5"/></svg>
                </div>
                <a href="/tour_list/{stop.location.state}/{toSlug(stop.location.name)}" class="ov-card-content">
                    <div class="ov-card-top">
                        <div class="ov-card-top-left">
                            <div class="tour-location">
                                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>
                                <span>{stateInfo?.name}, India</span>
                            </div>
                            <h4 class="tour-title">{stop.location.name}</h4>
                        </div>
                        <div class="ov-card-top-right">
                            <span class="ov-card-cat">
                                <i class="fa-solid {getCategoryIcon(stop.location.category)}"></i>
                                {getCategoryLabel(stop.location.category)}
                            </span>
                            <div class="ov-card-price">{formatCost(stop.location.average_cost)} <span>/ person</span></div>
                        </div>
                    </div>
                    {#if stop.reason && stop.reason !== 'manually added'}
                        <p class="ov-card-reason">{stop.reason}</p>
                    {/if}
                    {#if stop.detail}
                        <p class="ov-card-detail">{stop.detail}</p>
                    {/if}
                    <div class="ov-card-meta">
                        {#if stop.arrive && stop.depart}
                            <span class="ov-card-time">
                                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                                {stop.arrive} – {stop.depart}
                            </span>
                        {/if}
                        <span class="ov-card-dur">
                            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                            {formatDuration(stop.location.average_duration)} visit
                        </span>
                        <span class="ov-card-hours">
                            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>
                            {stop.location.opening_time} – {stop.location.closing_time}
                        </span>
                    </div>
                    {#if stop.warning}
                        <div class="ov-warning">
                            <i class="fa-solid fa-triangle-exclamation"></i> {stop.warning}
                        </div>
                    {/if}
                </a>
                <button class="ov-remove" onclick={() => { removeStop(i); const it = getItinerary(); results = it ? it.stops : []; if (!it) showResults = false; else rescheduleStops(); }} aria-label="Remove">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                </button>
            </div>
        {/each}
        </div>
    {:else}
        <p class="section-desc" style="text-align:center;padding:60px 0">Nothing in {stateInfo?.name} closely matches that. Try different keywords or browse the locations manually.</p>
    {/if}

</div>
</div>
</div>
{/if}

<style>
    /* ── Section ─────────────────────────────────── */
    .tours-section {
        padding: 100px 0 120px;
        background: var(--clr-bg-white);
        position: relative;
    }

    /* ── Back link ───────────────────────────────── */
    .back-link {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        font-family: var(--font-secondary);
        font-size: 13px;
        font-weight: var(--fw-medium);
        color: var(--clr-primary);
        text-decoration: none;
        text-transform: uppercase;
        letter-spacing: 2px;
        margin-bottom: 24px;
        transition: gap 0.2s;
    }
    .back-link:hover { gap: 12px; }

    /* ── Section heading ─────────────────────────── */
    .section-subtitle {
        font-family: var(--font-secondary);
        font-size: 13px;
        font-weight: var(--fw-medium);
        color: var(--clr-primary);
        text-transform: uppercase;
        letter-spacing: 3px;
        display: block;
        margin-bottom: 10px;
    }
    .section-title {
        font-family: var(--font-secondary);
        font-size: 52px;
        line-height: 1em;
        font-weight: var(--fw-medium);
        color: var(--clr-heading);
        letter-spacing: -2px;
        margin-bottom: 16px;
        text-wrap: balance;
    }
    .section-title i { color: var(--clr-primary); font-style: normal; }
    .section-desc {
        font-family: var(--font-primary);
        font-size: var(--fs-body);
        color: var(--clr-body);
        line-height: var(--lh-body);
        margin-bottom: 32px;
    }

    /* ── Sticky left ────────────────────────────── */
    .tours-left { position: sticky; top: 60px; }

    /* ── Planner card ───────────────────────────── */
    .planner-card {
        background: var(--clr-bg-light);
        border: 1px solid var(--clr-bg-light);
        border-radius: 24px;
        padding: 28px;
    }

    /* ── AI form ────────────────────────────────── */
    .ai-form textarea {
        width: 100%;
        padding: 16px 18px;
        border: 1px solid rgba(0,0,0,0.06);
        border-radius: 16px;
        font-family: var(--font-primary);
        font-size: 15px;
        color: var(--clr-heading);
        background: var(--clr-white);
        resize: none;
        outline: none;
        line-height: 1.6;
        transition: border-color 0.25s, box-shadow 0.25s;
    }
    .ai-form textarea::placeholder { color: rgba(0,0,0,0.25); }
    .ai-form textarea:focus {
        border-color: var(--clr-primary);
        box-shadow: 0 0 0 3px rgba(32,149,174,0.08);
    }

    .quick-tags {
        display: flex;
        gap: 6px;
        flex-wrap: wrap;
        margin: 14px 0 20px;
    }
    .qtag {
        padding: 6px 12px;
        border: 1px solid rgba(0,0,0,0.06);
        border-radius: 50px;
        background: var(--clr-white);
        cursor: pointer;
        font-family: var(--font-secondary);
        font-size: 12px;
        font-weight: var(--fw-medium);
        color: var(--clr-body);
        letter-spacing: 0.5px;
        display: inline-flex;
        align-items: center;
        gap: 5px;
        transition: all 0.25s;
    }
    .qtag i { font-size: 10px; color: var(--clr-primary); }
    .qtag:hover {
        border-color: var(--clr-primary);
        color: var(--clr-primary);
    }

    .trip-row {
        display: flex;
        gap: 10px;
        margin-bottom: 20px;
    }
    .date-pill, .days-pill {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 10px 16px;
        background: var(--clr-white);
        border: 1px solid rgba(0,0,0,0.06);
        border-radius: 16px;
        cursor: pointer;
        text-align: left;
        flex: 1;
        transition: border-color 0.25s;
    }
    .date-pill:hover, .days-pill:hover { border-color: var(--clr-primary); }
    .date-icon {
        width: 42px; height: 42px;
        display: flex; align-items: center; justify-content: center;
        background: var(--clr-bg-light);
        border: 1px solid var(--clr-bg-light);
        border-radius: 50%;
        flex-shrink: 0;
        color: var(--clr-primary);
        font-size: 15px;
    }
    .date-fields {
        flex: 1;
    }
    .date-fields small {
        display: block;
        font-family: var(--font-primary);
        font-size: 12px;
        color: var(--clr-body);
        line-height: 1;
        margin-bottom: 4px;
    }
    .date-display {
        display: block;
        font-family: var(--font-primary);
        font-size: 15px;
        font-weight: var(--fw-medium);
        color: var(--clr-heading);
        line-height: 1.2;
    }
    .date-hidden {
        position: absolute;
        opacity: 0;
        pointer-events: none;
        width: 0; height: 0;
    }
    .date-fields select {
        display: block;
        width: 100%;
        font-family: var(--font-primary);
        font-size: 15px;
        font-weight: var(--fw-medium);
        color: var(--clr-heading);
        border: none;
        background: none;
        outline: none;
        padding: 0;
        cursor: pointer;
        -webkit-appearance: none;
        -moz-appearance: none;
        appearance: none;
    }

    /* butn-arrow (teal pill, white circle) */
    .butn-arrow {
        width: 100%;
        height: 52px;
        padding: 0 8px 0 24px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: var(--clr-primary);
        border-radius: 50px;
        border: none;
        cursor: pointer;
        transition: opacity 0.2s;
    }
    .butn-arrow:disabled { opacity: 0.45; cursor: not-allowed; }
    .butn-arrow .btn-text {
        font-family: var(--font-primary);
        font-size: 15px;
        font-weight: var(--fw-regular);
        color: var(--clr-white);
        white-space: nowrap;
    }
    .butn-arrow .arrow-wrap {
        width: 36px; height: 36px;
        border-radius: 50%;
        background: var(--clr-white);
        flex-shrink: 0;
        position: relative;
        overflow: hidden;
    }
    .butn-arrow .arrow-inner { position: absolute; inset: 0; }
    .butn-arrow .arr {
        position: absolute; inset: 0;
        display: flex; align-items: center; justify-content: center;
        transition: transform 0.35s ease;
    }
    .butn-arrow .arr:first-child { transform: translateY(-100%); }
    .butn-arrow .arr:last-child { transform: translateY(0); }
    .butn-arrow:hover .arr:first-child { transform: translateY(0); }
    .butn-arrow:hover .arr:last-child { transform: translateY(100%); }
    .butn-arrow .arr i { font-size: 12px; color: var(--clr-primary); }

    /* ── Divider + browse label ──────────────────── */
    .left-divider {
        height: 1px;
        background: rgba(0,0,0,0.06);
        margin: 32px 0 20px;
    }
    .browse-label {
        font-family: var(--font-secondary);
        font-size: 12px;
        font-weight: var(--fw-medium);
        text-transform: uppercase;
        letter-spacing: 2px;
        color: var(--clr-body);
        display: block;
        margin-bottom: 12px;
    }

    /* ── Filter pills ────────────────────────────── */
    .filter-pills { display: flex; gap: 6px; flex-wrap: wrap; }
    .pill {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        padding: 6px 14px;
        border: 1px solid rgba(0,0,0,0.1);
        border-radius: 50px;
        background: none;
        cursor: pointer;
        font-family: var(--font-secondary);
        font-size: 12px;
        font-weight: var(--fw-medium);
        text-transform: uppercase;
        letter-spacing: 1px;
        color: var(--clr-body);
        transition: all 0.25s;
    }
    .pill:hover { border-color: var(--clr-primary); color: var(--clr-primary); }
    .pill.active { background: var(--clr-primary); border-color: var(--clr-primary); color: var(--clr-white); }

    /* ── Tour card items ─────────────────────────── */
    .tours-items .tour-card {
        display: block;
        text-decoration: none;
        margin-top: 60px;
        border-radius: 0 0 24px 24px;
        opacity: 0;
        transform: translateY(50px);
    }
    .tours-items .tour-card:first-child { margin-top: 0; }
    .tours-items .tour-card.visible { animation: itemReveal 0.85s cubic-bezier(.22,1,.36,1) forwards; }
    .tours-items .tour-card.visible { transition: transform 0.4s ease; }
    .tours-items .tour-card.visible:hover { transform: translateY(-10px); }

    @keyframes itemReveal {
        from { opacity: 0; transform: translateY(50px); }
        to   { opacity: 1; transform: translateY(0); }
    }

    .tour-card .tour-media {
        position: relative; overflow: hidden;
        height: 400px; border-radius: 24px 24px 0 0;
    }
    .tour-card .tour-media img {
        width: 100%; height: 500px;
        object-fit: cover; object-position: center;
        display: block; border-radius: 24px 24px 0 0;
        will-change: transform;
    }
    .tour-card .clicko {
        position: absolute; top: 20px; right: 20px;
        width: 55px; height: 55px;
        display: flex; align-items: center; justify-content: center;
        border-radius: 50%; background: var(--clr-white);
        color: var(--clr-heading); z-index: 2;
        border: 1px solid var(--clr-white);
        visibility: hidden; opacity: 0;
        transition: opacity 0.4s ease, visibility 0.4s ease;
    }
    .tour-card:hover .clicko { visibility: visible; opacity: 1; }
    .tour-card .clicko svg { transition: transform 0.3s ease; }
    .tour-card:hover .clicko svg { transform: translate(2px, -2px); }

    .gem-badge {
        position: absolute; top: 20px; left: 20px;
        display: flex; align-items: center; gap: 6px;
        padding: 6px 14px; border-radius: 50px;
        background: rgba(0,0,0,0.5);
        backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
        font-family: var(--font-secondary); font-size: 12px;
        font-weight: var(--fw-medium); text-transform: uppercase;
        letter-spacing: 1px; color: #ffd700; z-index: 2;
    }

    .tour-card .tour-content {
        display: flex; align-items: center; justify-content: space-between;
        gap: 20px; padding: 25px;
        background: var(--clr-white); border-radius: 0 0 24px 24px;
        box-shadow: 0 8px 30px rgba(15,36,84,0.08);
    }
    .tour-card .tour-header { flex: 1; }
    .tour-card .tour-location { display: flex; align-items: center; gap: 6px; margin-bottom: 6px; }
    .tour-card .tour-location svg { color: var(--clr-primary); flex-shrink: 0; }
    .tour-card .tour-location span { font-family: var(--font-primary); font-size: 13px; color: var(--clr-body); }
    .tour-card .tour-title {
        font-family: var(--font-secondary); font-size: 24px;
        font-weight: var(--fw-medium); color: var(--clr-heading);
        line-height: 1.2; margin: 0;
    }
    .tour-card .tour-info {
        padding: 10px 15px; background: var(--clr-bg-light);
        border: 1px solid var(--clr-bg-light); border-radius: 15px; flex-shrink: 0;
    }
    .tour-card .tour-duration { display: flex; align-items: center; gap: 10px; }
    .tour-card .tour-icon {
        width: 45px; height: 45px;
        display: flex; align-items: center; justify-content: center;
        background: var(--clr-white); border: 1px solid var(--clr-bg-light);
        border-radius: 50%; flex-shrink: 0; color: var(--clr-primary);
    }
    .tour-card .tour-meta small { display: block; margin-bottom: 2px; color: var(--clr-body); font-size: 13px; line-height: 1; }
    .tour-card .tour-meta span { color: var(--clr-heading); font-size: var(--fs-body); font-weight: var(--fw-medium); line-height: 1; }

    .tour-card .tour-price-wrap { display: flex; flex-direction: column; align-items: flex-end; gap: 8px; flex-shrink: 0; }
    .tour-card .tour-cat {
        display: inline-flex; align-items: center; gap: 5px;
        padding: 3px 12px; background: var(--clr-primary); color: #fff;
        border-radius: 999px; font-size: 12px; font-weight: var(--fw-medium);
        text-transform: uppercase; letter-spacing: 0.5px;
    }
    .tour-card .tour-price { color: var(--clr-primary); font-size: 24px; font-weight: var(--fw-medium); line-height: 1; }
    .tour-card .tour-price span { color: var(--clr-body); font-family: var(--font-primary); font-size: 13px; font-weight: var(--fw-regular); }

    .empty-state { text-align: center; padding: 80px 20px; color: rgba(0,0,0,0.2); }
    .empty-state i { font-size: 48px; display: block; margin-bottom: 16px; }

    /* ── Overlay ─────────────────────────────────── */
    .ov-wrapper { position: fixed; inset: 0; z-index: 200; }
    .ov-backdrop {
        position: absolute; inset: 0;
        background: rgba(15, 36, 84, 0.25);
        backdrop-filter: blur(4px); -webkit-backdrop-filter: blur(4px);
    }
    .ov-scroll {
        position: absolute; inset: 0;
        overflow-y: auto; overscroll-behavior: contain;
        display: flex; justify-content: center;
        padding: 60px 20px;
    }
    .ov-panel {
        width: 900px; max-width: 100%;
        background: var(--clr-bg-white);
        border-radius: 24px;
        padding: 60px 50px;
        box-shadow: 0 8px 30px rgba(15,36,84,0.08);
        align-self: flex-start;
    }

    .ov-head {
        display: flex; align-items: flex-start;
        justify-content: space-between; gap: 20px;
        margin-bottom: 40px;
    }
    .ov-close {
        background: none; border: none;
        cursor: pointer; color: var(--clr-body);
        padding: 4px; flex-shrink: 0;
        transition: color 0.2s;
    }
    .ov-close:hover { color: var(--clr-heading); }

    .ov-optimize {
        display: inline-flex; align-items: center; gap: 6px;
        margin-top: 10px; padding: 6px 14px;
        font-family: var(--font-secondary); font-size: 12px;
        font-weight: var(--fw-semibold); text-transform: uppercase;
        letter-spacing: 1.5px;
        color: var(--clr-primary); background: none;
        border: 1px solid var(--clr-primary); border-radius: 20px;
        cursor: pointer; transition: all 0.2s;
    }
    .ov-optimize:hover:not(:disabled) { background: var(--clr-primary); color: #fff; }
    .ov-optimize:disabled { opacity: 0.5; cursor: not-allowed; }
    .ov-optimize i { font-size: 11px; }

    .ov-day {
        font-family: var(--font-secondary); font-size: 13px;
        font-weight: var(--fw-medium); text-transform: uppercase;
        letter-spacing: 3px; color: var(--clr-primary);
        display: block; margin-top: 30px; margin-bottom: 6px;
    }
    .ov-list > .ov-day:first-child { margin-top: 0; }

    .ov-row {
        display: flex; align-items: flex-start; gap: 0;
        margin-top: 12px;
        background: var(--clr-white);
        border-radius: 16px;
        box-shadow: 0 2px 12px rgba(15,36,84,0.06);
        cursor: grab;
    }
    .ov-row:active { cursor: grabbing; }
    .ov-row.dragging { opacity: 0.4; }
    .ov-row.drag-over { box-shadow: 0 0 0 2px var(--clr-primary); }

    .ov-grip {
        display: flex; align-items: center; justify-content: center;
        width: 40px; flex-shrink: 0;
        color: rgba(0,0,0,0.2);
        padding-top: 24px; align-self: flex-start;
    }

    .ov-card-content {
        flex: 1; min-width: 0;
        display: flex; flex-direction: column; gap: 0;
        padding: 20px 14px 20px 0;
        text-decoration: none; color: inherit;
    }

    .ov-card-top {
        display: flex; align-items: flex-start; justify-content: space-between; gap: 16px;
    }
    .ov-card-top-left { flex: 1; min-width: 0; }
    .ov-card-top-right {
        display: flex; flex-direction: column; align-items: flex-end; gap: 6px; flex-shrink: 0;
    }

    .ov-card-content .tour-location { display: flex; align-items: center; gap: 6px; margin-bottom: 4px; }
    .ov-card-content .tour-location svg { color: var(--clr-primary); flex-shrink: 0; }
    .ov-card-content .tour-location span { font-family: var(--font-primary); font-size: 13px; color: var(--clr-body); }
    .ov-card-content .tour-title {
        font-family: var(--font-secondary); font-size: 20px;
        font-weight: var(--fw-medium); color: var(--clr-heading);
        line-height: 1.2; margin: 0;
    }

    .ov-card-cat {
        display: inline-flex; align-items: center; gap: 5px;
        padding: 3px 10px; background: var(--clr-primary); color: #fff;
        border-radius: 999px; font-size: 11px; font-weight: var(--fw-medium);
        text-transform: uppercase; letter-spacing: 0.5px;
        white-space: nowrap;
    }

    .ov-card-price {
        color: var(--clr-primary); font-size: 17px; font-weight: var(--fw-medium); line-height: 1;
        white-space: nowrap;
    }
    .ov-card-price span { color: var(--clr-body); font-family: var(--font-primary); font-size: 11px; font-weight: var(--fw-regular); }

    .ov-card-reason {
        margin: 10px 0 0;
        font-family: var(--font-primary); font-size: 13px;
        font-weight: var(--fw-medium); color: var(--clr-primary);
        line-height: 1.4;
    }

    .ov-card-detail {
        margin: 6px 0 0;
        font-family: var(--font-primary); font-size: 13px;
        color: var(--clr-body); line-height: 1.55;
    }

    .ov-card-meta {
        display: flex; align-items: center; gap: 14px; flex-wrap: wrap;
        margin-top: 12px;
        padding-top: 10px;
        border-top: 1px solid rgba(0,0,0,0.05);
    }
    .ov-card-time, .ov-card-dur, .ov-card-hours {
        display: inline-flex; align-items: center; gap: 5px;
        font-family: var(--font-primary); font-size: 12px; color: var(--clr-body);
    }
    .ov-card-time { font-weight: var(--fw-medium); color: var(--clr-heading); }
    .ov-card-meta svg { color: var(--clr-primary); flex-shrink: 0; }

    .ov-remove {
        width: 36px; height: 36px; flex-shrink: 0;
        display: flex; align-items: center; justify-content: center;
        background: none; border: 1px solid rgba(0,0,0,0.06);
        border-radius: 50%; cursor: pointer;
        color: var(--clr-body); margin-right: 12px;
        align-self: flex-start; margin-top: 22px;
    }
    .ov-remove:hover { border-color: #c0392b; color: #c0392b; }

    .ov-travel {
        display: flex; align-items: center; gap: 6px;
        justify-content: center;
        font-family: var(--font-primary); font-size: 12px;
        color: var(--clr-body); padding: 6px 0;
    }
    .ov-travel svg { color: var(--clr-primary); flex-shrink: 0; }

    .ov-warning {
        display: block;
        font-family: var(--font-primary); font-size: 12px;
        color: #c57600; margin-top: 8px;
        padding: 5px 10px; border-radius: 6px;
        background: #fff8ed;
    }
    .ov-warning i { margin-right: 4px; font-size: 11px; }
    .ov-recalc {
        display: inline-block; margin-left: 6px;
        font-size: 11px; color: var(--clr-primary); opacity: 0.8;
    }
    .ov-recalc i { margin-right: 3px; }

    /* ── Add to itinerary button (on card) ───────── */
    .add-itin-btn {
        position: absolute; bottom: 16px; right: 16px;
        width: 42px; height: 42px;
        border-radius: 50%;
        background: var(--clr-white);
        border: 1px solid rgba(0,0,0,0.06);
        display: flex; align-items: center; justify-content: center;
        cursor: pointer; z-index: 3;
        color: var(--clr-body);
        box-shadow: 0 4px 12px rgba(15,36,84,0.1);
    }
    .add-itin-btn .ico-check, .add-itin-btn .ico-cross { display: none; }
    .add-itin-btn:hover { color: var(--clr-primary); border-color: var(--clr-primary); }
    .add-itin-btn.added {
        background: var(--clr-primary); border-color: var(--clr-primary); color: var(--clr-white);
    }
    .add-itin-btn.added .ico-plus { display: none; }
    .add-itin-btn.added .ico-check { display: block; }
    .add-itin-btn.added:hover { background: #c0392b; border-color: #c0392b; }
    .add-itin-btn.added:hover .ico-check { display: none; }
    .add-itin-btn.added:hover .ico-cross { display: block; }

    /* ── Itinerary counter (below filters) ──────── */
    .itin-cta {
        margin-top: 16px;
        padding-top: 16px;
        border-top: 1px solid rgba(0,0,0,0.06);
    }
    .itin-cta-text {
        font-family: var(--font-primary);
        font-size: 14px;
        color: var(--clr-body);
        line-height: var(--lh-body);
        margin: 0;
    }
    .itin-cta-text strong {
        color: var(--clr-heading);
        font-weight: var(--fw-medium);
    }
    .itin-cta-link {
        background: none; border: none; cursor: pointer;
        font-family: var(--font-secondary); font-size: 13px;
        font-weight: var(--fw-medium); color: var(--clr-primary);
        text-decoration: none; letter-spacing: 0.5px;
        margin-left: 2px;
    }
    .itin-cta-link:hover { text-decoration: underline; text-underline-offset: 3px; }
    .itin-cta-clear {
        background: none; border: none; cursor: pointer;
        font-family: var(--font-primary); font-size: 13px;
        color: rgba(0,0,0,0.3);
        margin-left: 4px;
    }
    .itin-cta-clear:hover { color: var(--clr-body); }


    /* ── Responsive ──────────────────────────────── */
    @media (max-width: 991px) {
        .tours-section { padding: 80px 0; }
        .section-title { font-size: 42px; }
        .tours-left { position: static; margin-bottom: 50px; }
        .tour-card .tour-content { flex-wrap: wrap; }
    }
    @media (max-width: 768px) {
        .tours-section { padding: 60px 0; }
        .section-title { font-size: 36px; }
        .tour-card .tour-media { height: 280px; }
        .tour-card .tour-media img { height: 380px; }
        .tour-card .tour-content { flex-direction: column; align-items: flex-start; gap: 16px; padding: 20px; }
        .tour-card .tour-info, .tour-card .tour-price-wrap { width: 100%; }
        .tour-card .tour-price-wrap { flex-direction: row; align-items: flex-start; justify-content: space-between; }
        .ov-panel { padding: 30px 20px; }
        .ov-card-top { flex-direction: column; gap: 8px; }
        .ov-card-top-right { flex-direction: row; align-items: center; gap: 10px; }
        .ov-card-meta { gap: 10px; }
    }
</style>
