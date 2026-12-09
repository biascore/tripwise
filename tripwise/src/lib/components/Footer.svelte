<script lang="ts">
    import { page } from '$app/state';

    const isLanding = $derived(page.url.pathname === '/');
    const isAuth = $derived(page.url.pathname === '/auth');
    const isDark = $derived(isLanding || isAuth);
</script>

{#if !isAuth}
<footer class="main-footer" class:dark={isDark}>
    <div class="footer-inner">
        <!-- top row: brand + nav -->
        <div class="footer-top">
            <a href="/" class="footer-brand">
                <span class="f-name">Tripwise</span>
                <span class="f-ai">ai</span>
            </a>
            <div class="footer-links">
                <a href="/">Home</a>
                <a href="/destinations">Destinations</a>
            </div>
        </div>

        <!-- divider -->
        <div class="footer-divider"></div>

        <!-- bottom row: copyright -->
        <div class="footer-bottom">
            <span class="footer-copy">&copy; {new Date().getFullYear()} Tripwise AI</span>
            <span class="footer-tagline">Explore smarter.</span>
        </div>
    </div>
</footer>
{/if}

<style>
    .main-footer {
        padding: 48px 48px 32px;
        background: var(--clr-bg-white);
    }
    .main-footer.dark {
        background: var(--clr-bg-dark);
    }

    .footer-inner {
        max-width: 1200px;
        margin: 0 auto;
    }

    /* ── Top row ── */
    .footer-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
    }

    .footer-brand {
        text-decoration: none;
        display: flex;
        align-items: baseline;
        gap: 3px;
    }
    .f-name {
        font-family: var(--font-secondary);
        font-size: 22px;
        font-weight: var(--fw-semi-bold);
        color: var(--clr-heading);
        text-transform: uppercase;
        letter-spacing: -0.5px;
        line-height: 1;
    }
    .f-ai {
        font-family: var(--font-secondary);
        font-size: 11px;
        font-weight: var(--fw-medium);
        color: var(--clr-primary);
        letter-spacing: 2px;
        line-height: 1;
    }
    .dark .f-name { color: var(--clr-white); }

    .footer-links {
        display: flex;
        gap: 32px;
    }
    .footer-links a {
        font-family: var(--font-secondary);
        font-size: 13px;
        font-weight: var(--fw-medium);
        text-transform: uppercase;
        letter-spacing: 3px;
        color: var(--clr-body);
        text-decoration: none;
        transition: color 0.3s;
    }
    .footer-links a:hover { color: var(--clr-primary); }
    .dark .footer-links a { color: rgba(255,255,255,0.35); }
    .dark .footer-links a:hover { color: var(--clr-white); }

    /* ── Divider ── */
    .footer-divider {
        height: 1px;
        background: rgba(0,0,0,0.06);
        margin: 24px 0;
    }
    .dark .footer-divider {
        background: rgba(255,255,255,0.08);
    }

    /* ── Bottom row ── */
    .footer-bottom {
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
    .footer-copy {
        font-family: var(--font-primary);
        font-size: 13px;
        color: rgba(0,0,0,0.3);
    }
    .footer-tagline {
        font-family: var(--font-secondary);
        font-size: 13px;
        font-weight: var(--fw-medium);
        color: var(--clr-primary);
        letter-spacing: 2px;
        text-transform: uppercase;
    }
    .dark .footer-copy { color: rgba(255,255,255,0.2); }

    /* ── Mobile ── */
    @media (max-width: 768px) {
        .main-footer { padding: 32px 20px 24px; }
        .footer-top { flex-direction: column; gap: 20px; }
        .footer-bottom { flex-direction: column; gap: 8px; text-align: center; }
    }
</style>
