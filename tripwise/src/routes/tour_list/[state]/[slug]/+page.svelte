<script lang="ts">
    import { onMount } from 'svelte';
    import { page } from '$app/state';
    import Lenis from '@studio-freight/lenis';
    import { getLocationBySlug, getLocationsByState, getCategoryLabel, getCategoryIcon, formatDuration, formatCost, toSlug } from '#lib/data/locations';
    import { STATES } from '#lib/data/states';
    import { getItinerary, addStop, removeStop, isInItinerary } from '#lib/stores/itinerary.svelte';

    const itinerary = $derived(getItinerary());
    const currentStopIndex = $derived(() => {
        if (!itinerary || !location) return -1;
        return itinerary.stops.findIndex(s => toSlug(s.location.name) === slug);
    });
    const prevStop = $derived(() => {
        const idx = currentStopIndex();
        if (!itinerary || idx <= 0) return null;
        return itinerary.stops[idx - 1];
    });
    const nextStop = $derived(() => {
        const idx = currentStopIndex();
        if (!itinerary || idx < 0 || idx >= itinerary.stops.length - 1) return null;
        return itinerary.stops[idx + 1];
    });

    const stateCode = $derived(page.params.state);
    const slug = $derived(page.params.slug);
    const location = $derived(getLocationBySlug(stateCode, slug));
    const stateInfo = $derived(STATES[stateCode]);

    const nearbyLocations = $derived(() => {
        if (!location) return [];
        return getLocationsByState(stateCode)
            .filter(l => l.name !== location.name)
            .slice(0, 3);
    });

    const tagList = $derived(location?.tags.split(',') || []);

    let heroImg: HTMLElement;

    onMount(() => {
        const lenis = new Lenis({
            duration: 1.4,
            easing: (t: number) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
            smoothWheel: true,
        });

        function raf(time: number) {
            lenis.raf(time);
            requestAnimationFrame(raf);
        }
        requestAnimationFrame(raf);

        lenis.on('scroll', (e: { scroll: number }) => {
            if (heroImg) {
                const offset = Math.min(150, -150 + e.scroll * 0.5);
                heroImg.style.transform = `translateY(${offset}px)`;
            }
        });

        return () => lenis.destroy();
    });
</script>

<svelte:head>
    <title>Tripwise AI - {location?.name || 'Location'}</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/bootstrap/5.2.0/css/bootstrap-grid.min.css">
</svelte:head>

{#if location}
<div class="detail-page">

    <!-- hero with parallax (matches destinations-isolated pattern) -->
    <header class="pg-hero section-padding">
        <div class="container">
            <div class="row mb-60 justify-content-center">
                <div class="col-md-8 text-center">
                    <div class="breadcrumb-row">
                        <a href="/destinations">Destinations</a>
                        <span class="sep">/</span>
                        <a href="/tour_list?state={stateCode}">{stateInfo?.name}</a>
                        <span class="sep">/</span>
                        <span class="current">{location.name}</span>
                    </div>
                    <div class="section-subtitle">
                        <i class="fa-solid {getCategoryIcon(location.category)}"></i>
                        {getCategoryLabel(location.category)}
                    </div>
                    <div class="section-title">{location.name}</div>
                </div>
            </div>
        </div>
        <div class="container-fluid px-0">
            <div class="height1">
                <div class="radius-mask">
                    <div class="bg-img" style="background-image: url('{stateInfo?.image}');" bind:this={heroImg}></div>
                </div>
            </div>
        </div>
    </header>

    <!-- content -->
    <div class="detail-body">
        <div class="container">
            <div class="row justify-content-between">

                <!-- left: sticky info card -->
                <div class="col-lg-4">
                    <div class="info-sticky">
                        <div class="info-card">
                            <h4>Visit Info</h4>

                            <div class="info-row">
                                <div class="info-icon">
                                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                                </div>
                                <div class="info-text">
                                    <small>Duration</small>
                                    <span>{formatDuration(location.average_duration)}</span>
                                </div>
                            </div>

                            <div class="info-row">
                                <div class="info-icon">
                                    <i class="fa-solid fa-indian-rupee-sign"></i>
                                </div>
                                <div class="info-text">
                                    <small>Average Cost</small>
                                    <span>{formatCost(location.average_cost)}</span>
                                </div>
                            </div>

                            <div class="info-row">
                                <div class="info-icon">
                                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>
                                </div>
                                <div class="info-text">
                                    <small>Open</small>
                                    <span>{location.days_open === 7 ? 'Every day' : `${location.days_open} days/week`}</span>
                                </div>
                            </div>

                            <div class="info-row">
                                <div class="info-icon">
                                    <i class="fa-solid fa-door-open"></i>
                                </div>
                                <div class="info-text">
                                    <small>Hours</small>
                                    <span>
                                        {#if location.opening_time === '00:00' && location.closing_time === '23:59'}
                                            Open 24 hours
                                        {:else}
                                            {location.opening_time} – {location.closing_time}
                                        {/if}
                                    </span>
                                </div>
                            </div>
                        </div>

                        <button
                            class="detail-add-btn"
                            class:added={isInItinerary(location)}
                            onclick={() => {
                                if (isInItinerary(location)) {
                                    const it = getItinerary();
                                    if (it) {
                                        const idx = it.stops.findIndex(s => s.location.name === location.name);
                                        if (idx >= 0) removeStop(idx);
                                    }
                                } else {
                                    addStop(location);
                                }
                            }}
                        >
                            {#if isInItinerary(location)}
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>
                                In Itinerary
                            {:else}
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
                                Add to Itinerary
                            {/if}
                        </button>

                        {#if location.hidden_gem}
                        <div class="gem-card">
                            <i class="fa-solid fa-gem"></i>
                            <span>Hidden Gem</span>
                            <p>This is an off-the-beaten-path destination most tourists miss.</p>
                        </div>
                        {/if}
                    </div>
                </div>

                <!-- right: description + tags + nearby -->
                <div class="col-lg-7">
                    <div class="detail-content">
                        <div class="location-pin">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>
                            <span>{stateInfo?.name}, India</span>
                            <span class="coords">{location.lat.toFixed(4)}°N, {location.long.toFixed(4)}°E</span>
                        </div>

                        <p class="detail-desc">{location.description}</p>

                        <div class="detail-tags">
                            {#each tagList as tag}
                                <span class="tag">{tag.replace(/_/g, ' ')}</span>
                            {/each}
                        </div>

                        <div class="map-wrap">
                            <iframe
                                src="https://www.openstreetmap.org/export/embed.html?bbox={location.long - 0.15},{location.lat - 0.15},{location.long + 0.15},{location.lat + 0.15}&layer=mapnik&marker={location.lat},{location.long}"
                                title="Map of {location.name}"
                                loading="lazy"
                            ></iframe>
                        </div>

                        <!-- nearby locations -->
                        {#if nearbyLocations().length > 0}
                        <div class="nearby-section">
                            <span class="section-subtitle">More to explore</span>
                            <h3 class="nearby-title">Other spots in {stateInfo?.name}</h3>

                            {#each nearbyLocations() as nearby}
                                <a href="/tour_list/{nearby.state}/{toSlug(nearby.name)}" class="nearby-card">
                                    <div class="nearby-left">
                                        <div class="nearby-icon">
                                            <i class="fa-solid {getCategoryIcon(nearby.category)}"></i>
                                        </div>
                                        <div>
                                            <span class="nearby-name">{nearby.name}</span>
                                            <span class="nearby-cat">{getCategoryLabel(nearby.category)} · {formatDuration(nearby.average_duration)}</span>
                                        </div>
                                    </div>
                                    <div class="nearby-price">{formatCost(nearby.average_cost)}</div>
                                </a>
                            {/each}
                        </div>
                        {/if}
                    </div>
                </div>

            </div>
        </div>
    </div>
    <!-- itinerary bar -->
    {#if itinerary && currentStopIndex() >= 0}
    <div class="itin-bar">
        <div class="itin-inner">
            <!-- prev -->
            {#if prevStop()}
                <a href="/tour_list/{prevStop()!.location.state}/{toSlug(prevStop()!.location.name)}" class="itin-nav itin-prev">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6"/></svg>
                    <span>{prevStop()!.location.name}</span>
                </a>
            {:else}
                <div class="itin-nav itin-spacer"></div>
            {/if}

            <!-- stop dots -->
            <div class="itin-dots">
                <span class="itin-label">Itinerary</span>
                <div class="itin-track">
                    {#each itinerary.stops as stop, i}
                        <a
                            href="/tour_list/{stop.location.state}/{toSlug(stop.location.name)}"
                            class="itin-dot"
                            class:active={i === currentStopIndex()}
                            title="{stop.location.name}"
                        >
                            <span class="dot-num">{i + 1}</span>
                        </a>
                        {#if i < itinerary.stops.length - 1}
                            <div class="itin-line" class:filled={i < currentStopIndex()}></div>
                        {/if}
                    {/each}
                </div>
            </div>

            <!-- next -->
            {#if nextStop()}
                <a href="/tour_list/{nextStop()!.location.state}/{toSlug(nextStop()!.location.name)}" class="itin-nav itin-next">
                    <span>{nextStop()!.location.name}</span>
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"/></svg>
                </a>
            {:else}
                <div class="itin-nav itin-spacer"></div>
            {/if}

            <!-- back to list -->
            <a href="/tour_list?state={stateCode}" class="itin-back" title="Back to itinerary">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
            </a>
        </div>
    </div>
    {/if}

</div>

{:else}
<div class="not-found">
    <h2>Location not found</h2>
    <p>The location you're looking for doesn't exist.</p>
    <a href="/destinations" class="butn-arrow">
        <span class="btn-text">Back to destinations</span>
        <span class="arrow-wrap">
            <span class="arrow-inner">
                <span class="arr"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#0f2454" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg></span>
                <span class="arr"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#0f2454" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg></span>
            </span>
        </span>
    </a>
</div>
{/if}

<style>
    .detail-page { background: var(--clr-bg-white); }

    /* ── Hero (matches destinations-isolated) ────── */
    .section-padding { padding: 120px 0 0; }
    .mb-60 { margin-bottom: 60px; }
    .text-center { text-align: center; }
    .px-0 { padding-left: 0 !important; padding-right: 0 !important; }

    .breadcrumb-row {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        font-family: var(--font-secondary);
        font-size: 13px;
        text-transform: uppercase;
        letter-spacing: 2px;
        margin-bottom: 16px;
    }
    .breadcrumb-row a {
        color: var(--clr-body);
        text-decoration: none;
        transition: color 0.2s;
    }
    .breadcrumb-row a:hover { color: var(--clr-primary); }
    .breadcrumb-row .sep { color: rgba(0,0,0,0.2); }
    .breadcrumb-row .current { color: var(--clr-heading); font-weight: var(--fw-medium); }

    .section-subtitle {
        font-family: var(--font-secondary);
        font-size: 13px;
        font-weight: var(--fw-medium);
        color: var(--clr-primary);
        text-transform: uppercase;
        letter-spacing: 3px;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 6px;
        margin-bottom: 12px;
    }
    .section-title {
        font-family: var(--font-secondary);
        font-size: clamp(40px, 6vw, 60px);
        line-height: 1em;
        font-weight: var(--fw-medium);
        color: var(--clr-heading);
        letter-spacing: -2px;
    }

    .pg-hero { position: relative; background: var(--clr-bg-white); }
    .pg-hero .height1 {
        height: 500px;
        border-radius: 100px;
        overflow: hidden;
        position: relative;
    }
    .pg-hero .radius-mask {
        height: 100%;
        border-radius: 100px;
        overflow: hidden;
        position: relative;
    }
    .pg-hero .bg-img {
        height: 800px;
        background-position: center;
        background-size: cover;
        border-radius: inherit;
        will-change: transform;
        transform: translateY(-150px);
    }

    /* ── Detail body (two-column) ────────────────── */
    .detail-body { padding: 80px 0 120px; }

    .info-sticky { position: sticky; top: 100px; }

    .info-card {
        background: var(--clr-bg-white);
        border: 1px solid rgba(0,0,0,0.07);
        border-radius: 24px;
        padding: 30px 24px;
        box-shadow: 0 8px 30px rgba(15,36,84,0.06);
        margin-bottom: 20px;
    }
    .info-card h4 {
        font-family: var(--font-secondary);
        font-size: 22px;
        font-weight: var(--fw-semi-bold);
        color: var(--clr-heading);
        margin-bottom: 20px;
    }
    .info-row {
        display: flex;
        align-items: center;
        gap: 14px;
        padding: 14px 0;
        border-bottom: 1px solid rgba(0,0,0,0.05);
    }
    .info-row:last-child { border-bottom: none; }
    .info-icon {
        width: 45px; height: 45px;
        display: flex; align-items: center; justify-content: center;
        background: var(--clr-bg-light);
        border: 1px solid var(--clr-bg-light);
        border-radius: 50%;
        flex-shrink: 0;
        color: var(--clr-primary);
        font-size: 15px;
    }
    .info-text small {
        display: block; margin-bottom: 2px;
        color: var(--clr-body); font-size: 13px; line-height: 1;
    }
    .info-text span {
        color: var(--clr-heading); font-size: var(--fs-body);
        font-weight: var(--fw-medium); line-height: 1;
    }

    .detail-add-btn {
        width: 100%;
        padding: 14px 20px;
        border-radius: 50px;
        border: 1px solid rgba(0,0,0,0.08);
        background: var(--clr-bg-white);
        cursor: pointer;
        font-family: var(--font-secondary);
        font-size: 14px;
        font-weight: var(--fw-medium);
        color: var(--clr-heading);
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        margin-bottom: 20px;
        transition: all 0.25s;
    }
    .detail-add-btn:hover { border-color: var(--clr-primary); color: var(--clr-primary); }
    .detail-add-btn.added {
        background: var(--clr-primary); border-color: var(--clr-primary); color: var(--clr-white);
    }
    .detail-add-btn.added:hover { background: #c0392b; border-color: #c0392b; }

    .gem-card {
        background: linear-gradient(135deg, rgba(255,215,0,0.06), rgba(255,215,0,0.02));
        border: 1px solid rgba(255,215,0,0.15);
        border-radius: 20px;
        padding: 20px 24px;
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
    }
    .gem-card i { color: #d4a017; font-size: 16px; }
    .gem-card span {
        font-family: var(--font-secondary);
        font-size: 16px;
        font-weight: var(--fw-semi-bold);
        color: #d4a017;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    .gem-card p {
        width: 100%;
        font-size: 14px;
        color: var(--clr-body);
        margin: 0;
        line-height: 1.5;
    }

    /* ── Right content ───────────────────────────── */
    .detail-content { padding-top: 10px; }

    .location-pin {
        display: flex;
        align-items: center;
        gap: 6px;
        margin-bottom: 20px;
        font-size: 14px;
        color: var(--clr-body);
    }
    .location-pin svg { color: var(--clr-primary); flex-shrink: 0; }
    .location-pin .coords {
        margin-left: auto;
        font-family: monospace;
        font-size: 12px;
        color: rgba(0,0,0,0.3);
    }

    .detail-desc {
        font-size: 18px;
        line-height: 1.85;
        color: var(--clr-body);
        margin-bottom: 30px;
    }

    .detail-tags {
        display: flex;
        gap: 8px;
        flex-wrap: wrap;
        margin-bottom: 40px;
    }
    .tag {
        font-size: 13px;
        padding: 6px 16px;
        border-radius: 50px;
        background: var(--clr-bg-light);
        color: var(--clr-body);
        font-weight: var(--fw-medium);
        text-transform: capitalize;
        font-family: var(--font-secondary);
        letter-spacing: 0.5px;
    }

    .map-wrap {
        border-radius: 24px;
        overflow: hidden;
        height: 280px;
        margin-bottom: 60px;
        border: 1px solid rgba(0,0,0,0.05);
    }
    .map-wrap iframe {
        width: 100%;
        height: 100%;
        border: none;
        display: block;
    }

    /* ── Nearby ──────────────────────────────────── */
    .nearby-title {
        font-family: var(--font-secondary);
        font-size: 32px;
        font-weight: var(--fw-medium);
        color: var(--clr-heading);
        letter-spacing: -1px;
        margin-bottom: 20px;
    }
    .nearby-card {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 18px 20px;
        border: 1px solid rgba(0,0,0,0.05);
        border-radius: 16px;
        text-decoration: none;
        margin-bottom: 12px;
        transition: transform 0.3s ease, box-shadow 0.3s;
    }
    .nearby-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 24px rgba(15,36,84,0.08);
    }
    .nearby-left {
        display: flex;
        align-items: center;
        gap: 14px;
    }
    .nearby-icon {
        width: 42px; height: 42px;
        border-radius: 50%;
        background: rgba(32,149,174,0.08);
        display: flex;
        align-items: center;
        justify-content: center;
        color: var(--clr-primary);
        font-size: 15px;
        flex-shrink: 0;
    }
    .nearby-name {
        display: block;
        font-size: 16px;
        font-weight: var(--fw-medium);
        color: var(--clr-heading);
        margin-bottom: 2px;
    }
    .nearby-cat {
        font-size: 13px;
        color: var(--clr-body);
    }
    .nearby-price {
        font-size: 18px;
        font-weight: var(--fw-medium);
        color: var(--clr-primary);
        white-space: nowrap;
    }

    /* ── Not found ───────────────────────────────── */
    .not-found {
        min-height: 60vh;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        padding: 40px;
    }

    /* butn-arrow (matches tours-isolated) */
    .butn-arrow {
        height: 55px;
        padding: 0 10px 0 25px;
        display: inline-flex !important;
        align-items: center;
        gap: 15px;
        background: var(--clr-primary);
        border-radius: 50px;
        text-decoration: none;
        transition: background 0.3s ease;
    }
    .butn-arrow .btn-text {
        font-family: var(--font-primary);
        font-size: var(--fs-body);
        font-weight: var(--fw-regular);
        color: var(--clr-white);
        line-height: 1;
        white-space: nowrap;
    }
    .butn-arrow .arrow-wrap {
        width: 38px; height: 38px;
        border-radius: 50%;
        background: var(--clr-white);
        flex-shrink: 0;
        position: relative;
        overflow: hidden;
    }
    .butn-arrow .arrow-wrap .arrow-inner { position: absolute; inset: 0; }
    .butn-arrow .arrow-wrap .arrow-inner .arr {
        position: absolute; inset: 0;
        display: flex; align-items: center; justify-content: center;
        transition: transform 0.35s ease;
    }
    .butn-arrow .arrow-wrap .arrow-inner .arr:first-child { transform: translateY(-100%); }
    .butn-arrow .arrow-wrap .arrow-inner .arr:last-child { transform: translateY(0); }
    .butn-arrow:hover .arrow-wrap .arrow-inner .arr:first-child { transform: translateY(0); }
    .butn-arrow:hover .arrow-wrap .arrow-inner .arr:last-child { transform: translateY(100%); }

    @media (max-width: 991px) {
        .pg-hero .height1 { height: 350px; border-radius: 40px; }
        .pg-hero .radius-mask { border-radius: 40px; }
        .pg-hero .bg-img { height: 500px; }
        .info-sticky { position: static; margin-bottom: 40px; }
        .detail-body { padding: 50px 0 80px; }
    }
    @media (max-width: 767px) {
        .section-padding { padding: 80px 0 0; }
        .pg-hero .height1 { height: 250px; border-radius: 24px; }
        .pg-hero .radius-mask { border-radius: 24px; }
        .pg-hero .bg-img { height: 350px; }
    }

    /* ── Itinerary bar ──────────────────────────── */
    .itin-bar {
        position: fixed;
        bottom: 0; left: 0; right: 0;
        z-index: 90;
        background: rgba(255,255,255,0.95);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border-top: 1px solid rgba(0,0,0,0.06);
        box-shadow: 0 -4px 24px rgba(15,36,84,0.06);
        padding: 14px 24px;
    }
    .itin-inner {
        max-width: 1140px;
        margin: 0 auto;
        display: flex;
        align-items: center;
        gap: 16px;
    }

    /* prev/next nav */
    .itin-nav {
        display: flex; align-items: center; gap: 6px;
        text-decoration: none;
        font-family: var(--font-secondary);
        font-size: 13px; font-weight: var(--fw-medium);
        color: var(--clr-body);
        text-transform: uppercase; letter-spacing: 1px;
        white-space: nowrap;
        transition: color 0.2s;
        min-width: 0;
    }
    .itin-nav span {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        max-width: 140px;
    }
    .itin-nav:hover { color: var(--clr-primary); }
    .itin-spacer { visibility: hidden; width: 100px; }

    /* dot track */
    .itin-dots {
        flex: 1;
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 6px;
        min-width: 0;
    }
    .itin-label {
        font-family: var(--font-secondary);
        font-size: 10px; font-weight: var(--fw-medium);
        text-transform: uppercase; letter-spacing: 2px;
        color: var(--clr-primary);
    }
    .itin-track {
        display: flex;
        align-items: center;
        gap: 0;
    }
    .itin-dot {
        width: 28px; height: 28px;
        border-radius: 50%;
        display: flex; align-items: center; justify-content: center;
        background: var(--clr-bg-light);
        text-decoration: none;
        transition: all 0.25s;
        flex-shrink: 0;
    }
    .itin-dot.active {
        background: var(--clr-primary);
    }
    .itin-dot .dot-num {
        font-family: var(--font-secondary);
        font-size: 12px; font-weight: var(--fw-semi-bold);
        color: var(--clr-body);
        line-height: 1;
    }
    .itin-dot.active .dot-num { color: var(--clr-white); }
    .itin-dot:hover:not(.active) { background: rgba(32,149,174,0.15); }

    .itin-line {
        width: 20px; height: 2px;
        background: rgba(0,0,0,0.08);
        flex-shrink: 0;
    }
    .itin-line.filled { background: var(--clr-primary); }

    /* back/close */
    .itin-back {
        width: 32px; height: 32px;
        border-radius: 50%;
        border: 1px solid rgba(0,0,0,0.08);
        display: flex; align-items: center; justify-content: center;
        color: var(--clr-body); text-decoration: none;
        flex-shrink: 0;
        transition: border-color 0.2s, color 0.2s;
    }
    .itin-back:hover { border-color: rgba(0,0,0,0.2); color: var(--clr-heading); }

    /* pad bottom of page when bar is visible */
    .detail-page:has(~ .itin-bar) .detail-body,
    .detail-page .detail-body { padding-bottom: 100px; }

    @media (max-width: 768px) {
        .itin-nav span { max-width: 80px; }
        .itin-line { width: 10px; }
        .itin-dot { width: 24px; height: 24px; }
        .itin-dot .dot-num { font-size: 11px; }
    }
</style>
