<script lang="ts">
    import { onMount } from 'svelte';
    import Lenis from '@studio-freight/lenis';
    import { STATE_LIST } from '#lib/data/states';

    let bgImg: HTMLElement;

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
            if (bgImg) {
                const offset = Math.min(150, -150 + e.scroll * 0.5);
                bgImg.style.transform = `translateY(${offset}px)`;
            }
        });

        return () => lenis.destroy();
    });
</script>

<svelte:head>
    <title>Tripwise AI - Destinations</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/bootstrap/5.2.0/css/bootstrap-grid.min.css">
</svelte:head>

<!-- hero -->
<header class="pg-hero section-padding">
    <div class="container">
        <div class="row mb-60 justify-content-center">
            <div class="col-md-6 text-center">
                <div class="section-subtitle">Explore Our Tours</div>
                <div class="section-title">Explore India's <i>best destinations</i></div>
            </div>
        </div>
    </div>
    <div class="container-fluid px-0">
        <div class="height1">
            <div class="radius-mask">
                <div class="bg-img" style="background-image: url('/images/dest-hero.jpg');" bind:this={bgImg}></div>
            </div>
        </div>
    </div>
</header>

<!-- cool looking scroll text after hero -->
<div class="scrolling-ticker">
    <div class="ticker-wrapper">
        <div class="ticker-content">
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Flight Booking</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Hotel Reservations</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Holiday Packages</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Cruise Tours</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>City Tours</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Adventure Trips</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Honeymoon Packages</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Group Travel</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Business Travel</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Custom Itineraries</span>
        </div>
        <div class="ticker-content" aria-hidden="true">
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Flight Booking</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Hotel Reservations</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Holiday Packages</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Cruise Tours</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>City Tours</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Adventure Trips</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Honeymoon Packages</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Group Travel</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Business Travel</span>
            <span><svg class="star-ico" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>Custom Itineraries</span>
        </div>
    </div>
</div>

<!-- the diff cities you visit -->
<div class="destination section-padding pt-0">
    <div class="container">
        <div class="row">

            {#each STATE_LIST as st}
            <div class="col-lg-4 col-md-12 mb-60">
                <div class="item transition-inner-all">
                    <img src={st.image} class="img-fluid" alt={st.name}>
                    <div class="cont hover">
                        <div class="wrap">
                            <span class="title">{st.name}</span>
                            <div class="link">
                                <a href="/tour_list?state={st.code}">
                                    <div class="category">{st.tourCount} Tour Packages</div>
                                    <span class="arrow-ico">
                                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
                                    </span>
                                </a>
                            </div>
                            <div class="overlay"></div>
                        </div>
                    </div>
                </div>
            </div>
            {/each}

        </div>
    </div>
</div>

<style>
    .section-padding { padding: 120px 0 0; }
    .pt-0 { padding-top: 0 !important; }
    .mb-60 { margin-bottom: 60px; }
    .text-center { text-align: center; }

    .section-subtitle {
        font-family: var(--font-secondary);
        font-size: 13px;
        font-weight: var(--fw-medium);
        color: var(--clr-primary);
        text-transform: uppercase;
        letter-spacing: 3px;
        display: block;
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
    .section-title i {
        color: var(--clr-primary);
        font-style: normal;
    }

    .pg-hero {
        position: relative;
        background: var(--clr-bg-white);
    }
    .pg-hero .height1 {
        height: 700px;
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
        height: 1000px;
        background-position: center;
        background-size: cover;
        border-radius: inherit;
        will-change: transform;
        transform: translateY(-150px);
    }

    .scrolling-ticker {
        padding: 90px 0;
        overflow: hidden;
    }
    .ticker-wrapper {
        --gap: 30px;
        display: flex;
        overflow: hidden;
        user-select: none;
        gap: var(--gap);
        align-items: center;
        mask-image: linear-gradient(to right, transparent 6%, #000 20%, #000 80%, transparent 92%);
        -webkit-mask-image: linear-gradient(to right, transparent 6%, #000 20%, #000 80%, transparent 92%);
    }
    .ticker-content {
        flex-shrink: 0;
        display: flex;
        gap: var(--gap);
        min-width: 100%;
        animation: tickerScroll 200s linear infinite;
    }
    .ticker-content span {
        display: inline-flex;
        align-items: center;
        gap: 16px;
        font-family: var(--font-secondary);
        font-size: clamp(60px, 9vw, 120px);
        line-height: 1em;
        font-weight: var(--fw-medium);
        color: rgba(15, 36, 84, 0.10);
        text-transform: uppercase;
        white-space: nowrap;
    }
    .star-ico {
        width: 0.5em;
        height: 0.5em;
        flex-shrink: 0;
        color: rgba(15, 36, 84, 0.15);
    }
    @keyframes tickerScroll {
        from { transform: translateX(0); }
        to   { transform: translateX(calc(-100% - var(--gap))); }
    }

    .destination {
        position: relative;
        overflow: hidden;
    }
    .destination .item {
        position: relative;
        border-radius: 24px;
        overflow: hidden;
        transition: transform 0.65s cubic-bezier(.05, .2, .1, 1);
        cursor: pointer;
        margin-top: 10px;
    }
    .destination .item:hover { transform: translateY(-5px); }
    .destination .item img {
        width: 100%;
        height: 480px;
        object-fit: cover;
        object-position: center;
        display: block;
        border-radius: 10px;
        transition: transform 0.65s cubic-bezier(.05, .2, .1, 1);
    }
    .destination .item:hover img { transform: scale(1.1); }

    .destination .item .cont {
        opacity: 1;
        padding: 20px;
        display: flex;
        flex-direction: column;
        justify-content: flex-end;
        position: absolute;
        width: 100%;
        height: 100%;
        left: 0;
        top: 0;
    }
    .destination .item .cont .wrap {
        background: var(--clr-white);
        border-radius: 15px;
        z-index: 1;
        position: relative;
        overflow: hidden;
        padding: 15px 20px;
        display: flex;
        align-items: center;
    }
    .destination .item .cont .wrap .overlay {
        position: absolute;
        top: 0; left: 0;
        width: 100%; height: 100%;
        opacity: 0;
        visibility: hidden;
        transition: opacity 0.4s cubic-bezier(.5, 1, .89, 1), visibility 0.4s;
        background-color: var(--clr-primary);
        border-radius: 10px;
        z-index: 0;
    }
    .destination .item:hover .cont .wrap .overlay {
        opacity: 1;
        visibility: visible;
    }
    .destination .item .cont .title {
        color: var(--clr-heading);
        font-size: 24px;
        font-family: var(--font-secondary);
        line-height: 1em;
        font-weight: var(--fw-medium);
        position: relative;
        z-index: 1;
        transition: color 0.35s ease;
    }
    .destination .item:hover .cont.hover .title { color: var(--clr-white); }

    .destination .item .cont .link {
        position: relative;
        margin-left: auto;
        z-index: 1;
        overflow: hidden;
    }
    .destination .item .cont .link a { display: block; position: relative; }
    .destination .item .cont .link .category {
        color: var(--clr-body);
        font-size: 15px;
        white-space: nowrap;
        transform: translateY(0);
        opacity: 1;
        visibility: visible;
        transition: transform 0.4s cubic-bezier(.37, 0, .63, 1), opacity 0.4s ease, visibility 0.4s;
        display: block;
    }
    .destination .item:hover .cont .link .category {
        transform: translateY(-20px);
        opacity: 0;
        visibility: hidden;
    }
    .destination .item .cont .link .arrow-ico {
        position: absolute;
        right: 0; top: 50%;
        transform: translateY(100%);
        opacity: 0;
        color: var(--clr-white);
        transition: transform 0.3s ease, opacity 0.3s ease;
        display: flex;
        align-items: center;
        line-height: 22px;
    }
    .destination .item:hover .cont .link .arrow-ico {
        transform: translateY(-50%);
        opacity: 1;
    }

    @media (max-width: 991px) {
        .scrolling-ticker { padding: 40px 0; }
        .ticker-content span { font-size: 40px; }
        .pg-hero .height1 { height: 420px; border-radius: 40px; }
        .pg-hero .radius-mask { border-radius: 40px; }
        .pg-hero .bg-img { height: 520px; }
        .destination .item .cont .link { display: none; }
    }
    @media (max-width: 767px) {
        .section-padding { padding: 80px 0; }
        .scrolling-ticker { padding: 24px 0; }
        .ticker-content span { font-size: 60px; }
        .pg-hero .height1 { height: 300px; border-radius: 24px; }
        .pg-hero .radius-mask { border-radius: 24px; }
        .pg-hero .bg-img { height: 380px; }
    }
</style>
