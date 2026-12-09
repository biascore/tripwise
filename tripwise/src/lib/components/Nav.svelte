<script lang="ts">
    import { page } from '$app/state';
    import { goto } from '$app/navigation';
    import { onMount } from 'svelte';

    let userName = $state('');

    onMount(() => {
        try {
            const u = JSON.parse(localStorage.getItem('tw_user') || '{}');
            if (u.first_name) userName = `${u.first_name} ${u.last_name ?? ''}`.trim();
        } catch {}
    });

    function logout() {
        localStorage.removeItem('tw_token');
        localStorage.removeItem('tw_user');
        goto('/');
    }

    const isAuth = $derived(page.url.pathname === '/auth');
</script>

{#if !isAuth && userName}
<div class="user-pill">
    <span class="user-name">{userName}</span>
    <button class="logout-btn" onclick={logout} aria-label="Log out">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>
    </button>
</div>
{/if}

<style>
    .user-pill {
        position: fixed;
        top: 20px;
        right: 24px;
        z-index: 100;
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 6px 8px 6px 14px;
        background: rgba(255,255,255,0.85);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(0,0,0,0.07);
        border-radius: 50px;
    }
    .user-name {
        font-family: var(--font-secondary);
        font-size: 13px;
        font-weight: var(--fw-medium);
        color: var(--clr-body);
        letter-spacing: 0.3px;
        white-space: nowrap;
    }
    .logout-btn {
        background: none;
        border: 1px solid rgba(0,0,0,0.1);
        border-radius: 50%;
        width: 26px; height: 26px;
        display: flex;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        color: rgba(0,0,0,0.3);
        transition: border-color 0.2s, color 0.2s;
        flex-shrink: 0;
    }
    .logout-btn:hover {
        border-color: var(--clr-primary);
        color: var(--clr-primary);
    }
</style>
