<script lang="ts">
    import { goto } from '$app/navigation';
    import { onMount } from 'svelte';

    onMount(() => {
        if (localStorage.getItem('tw_token')) goto('/destinations');
    });

    type Errors = Record<string, string>;

    let activeTab = $state('login');
    let showLoginPw = $state(false);
    let showRegPw = $state(false);

    let loginEmail = $state('');
    let loginPassword = $state('');
    let loginErrors = $state<Errors>({});

    let regFirst = $state('');
    let regLast = $state('');
    let regEmail = $state('');
    let regPassword = $state('');
    let regErrors = $state<Errors>({});

    function isValidEmail(val: string) {
        return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val);
    }

    let loginLoading = $state(false);
    let regLoading = $state(false);

    async function handleLoginSubmit(e: Event) {
        e.preventDefault();
        const errors: Errors = {};
        if (!loginEmail) errors.email = 'Email is required';
        else if (!isValidEmail(loginEmail)) errors.email = 'Enter a valid email address';
        if (!loginPassword) errors.password = 'Password is required';
        loginErrors = errors;
        if (Object.keys(errors).length > 0) return;

        loginLoading = true;
        try {
            const res = await fetch('http://localhost:8000/api/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email: loginEmail, password: loginPassword })
            });
            const data = await res.json();
            if (!res.ok) { loginErrors = { password: data.detail ?? 'Login failed' }; return; }
            localStorage.setItem('tw_token', data.token);
            localStorage.setItem('tw_user', JSON.stringify({ first_name: data.first_name, last_name: data.last_name, email: data.email }));
            goto('/destinations');
        } catch {
            loginErrors = { password: 'Could not reach server' };
        } finally {
            loginLoading = false;
        }
    }

    async function handleRegisterSubmit(e: Event) {
        e.preventDefault();
        const errors: Errors = {};
        if (!regFirst) errors.first = 'First name is required';
        if (!regLast) errors.last = 'Last name is required';
        if (!regEmail) errors.email = 'Email is required';
        else if (!isValidEmail(regEmail)) errors.email = 'Enter a valid email address';
        if (!regPassword) errors.password = 'Password is required';
        else if (regPassword.length < 6) errors.password = 'Password must be at least 6 characters';
        regErrors = errors;
        if (Object.keys(errors).length > 0) return;

        regLoading = true;
        try {
            const res = await fetch('http://localhost:8000/api/auth/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ first_name: regFirst, last_name: regLast, email: regEmail, password: regPassword })
            });
            const data = await res.json();
            if (!res.ok) { regErrors = { email: data.detail ?? 'Registration failed' }; return; }
            localStorage.setItem('tw_token', data.token);
            localStorage.setItem('tw_user', JSON.stringify({ first_name: data.first_name, last_name: data.last_name, email: data.email }));
            goto('/destinations');
        } catch {
            regErrors = { email: 'Could not reach server' };
        } finally {
            regLoading = false;
        }
    }
</script>

<svelte:head>
    {#if activeTab === 'login'}
        <title>Tripwise AI - Sign In</title>
    {/if}

    {#if activeTab === 'register'}
        <title>Tripwise AI - Register</title>
    {/if}
</svelte:head>

<!-- scrolling background columns -->
<div class="bg-marq">
    <div class="bg-col">
        <div class="box">
            <div class="simg"><img src="/images/a1.jpg" alt=""></div>
            <div class="simg"><img src="/images/a2.jpg" alt=""></div>
            <div class="simg"><img src="/images/a3.jpg" alt=""></div>
            <div class="simg"><img src="/images/a4.jpg" alt=""></div>
        </div>
        <div class="box">
            <div class="simg"><img src="/images/a1.jpg" alt=""></div>
            <div class="simg"><img src="/images/a2.jpg" alt=""></div>
            <div class="simg"><img src="/images/a3.jpg" alt=""></div>
            <div class="simg"><img src="/images/a4.jpg" alt=""></div>
        </div>
    </div>
    <div class="bg-col rev">
        <div class="box">
            <div class="simg"><img src="/images/a.jpg" alt=""></div>
            <div class="simg"><img src="/images/c.jpg" alt=""></div>
            <div class="simg"><img src="/images/e.jpg" alt=""></div>
            <div class="simg"><img src="/images/f.jpg" alt=""></div>
        </div>
        <div class="box">
            <div class="simg"><img src="/images/a.jpg" alt=""></div>
            <div class="simg"><img src="/images/c.jpg" alt=""></div>
            <div class="simg"><img src="/images/e.jpg" alt=""></div>
            <div class="simg"><img src="/images/f.jpg" alt=""></div>
        </div>
    </div>
    <div class="bg-col">
        <div class="box">
            <div class="simg"><img src="/images/1.jpg" alt=""></div>
            <div class="simg"><img src="/images/2.jpg" alt=""></div>
            <div class="simg"><img src="/images/3.jpg" alt=""></div>
            <div class="simg"><img src="/images/4.jpg" alt=""></div>
        </div>
        <div class="box">
            <div class="simg"><img src="/images/1.jpg" alt=""></div>
            <div class="simg"><img src="/images/2.jpg" alt=""></div>
            <div class="simg"><img src="/images/3.jpg" alt=""></div>
            <div class="simg"><img src="/images/4.jpg" alt=""></div>
        </div>
    </div>
    <div class="bg-col rev">
        <div class="box">
            <div class="simg"><img src="/images/a1.jpg" alt=""></div>
            <div class="simg"><img src="/images/c.jpg" alt=""></div>
            <div class="simg"><img src="/images/a4.jpg" alt=""></div>
            <div class="simg"><img src="/images/e.jpg" alt=""></div>
        </div>
        <div class="box">
            <div class="simg"><img src="/images/a1.jpg" alt=""></div>
            <div class="simg"><img src="/images/c.jpg" alt=""></div>
            <div class="simg"><img src="/images/a4.jpg" alt=""></div>
            <div class="simg"><img src="/images/e.jpg" alt=""></div>
        </div>
    </div>
    <div class="bg-col">
        <div class="box">
            <div class="simg"><img src="/images/a2.jpg" alt=""></div>
            <div class="simg"><img src="/images/f.jpg" alt=""></div>
            <div class="simg"><img src="/images/1.jpg" alt=""></div>
            <div class="simg"><img src="/images/a3.jpg" alt=""></div>
        </div>
        <div class="box">
            <div class="simg"><img src="/images/a2.jpg" alt=""></div>
            <div class="simg"><img src="/images/f.jpg" alt=""></div>
            <div class="simg"><img src="/images/1.jpg" alt=""></div>
            <div class="simg"><img src="/images/a3.jpg" alt=""></div>
        </div>
    </div>
</div>

<!-- random floating things -->
<div class="deco star1"><img src="/images/star.png" alt=""></div>
<div class="deco star2"><img src="/images/flight-down.png" alt=""></div>
<div class="deco star3"><img src="/images/flight-up.png" alt=""></div>
<div class="deco star4"><img src="/images/compass.png" alt=""></div>

<div class="page-wrap">

    <div class="brand">
        <h2>Tripwise <i>AI</i></h2>
        <p>Your intelligent travel companion, plan smarter, explore further.</p>
    </div>

    <div class="auth-card">
        <div class="auth-tabs">
            <button class:active={activeTab === 'login'} onclick={() => activeTab = 'login'}>Sign In</button>
            <button class:active={activeTab === 'register'} onclick={() => activeTab = 'register'}>Create Account</button>
        </div>

        <!-- actual login panel -->
        {#if activeTab === 'login'}
        <div class="auth-panel">
            <form onsubmit={handleLoginSubmit} novalidate>

                <div class="form-group" class:has-error={loginErrors.email}>
                    <div class="form-icon">
                        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="16" rx="3"/><polyline points="2,4 12,13 22,4"/></svg>
                    </div>
                    <input type="email" placeholder="Email address" bind:value={loginEmail}>
                    {#if loginErrors.email}<span class="field-error">{loginErrors.email}</span>{/if}
                </div>

                <div class="form-group" class:has-error={loginErrors.password}>
                    <div class="form-icon">
                        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="11" width="14" height="11" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>
                    </div>
                    <input type={showLoginPw ? 'text' : 'password'} placeholder="Password" bind:value={loginPassword}>
                    {#if loginErrors.password}<span class="field-error">{loginErrors.password}</span>{/if}
                    <button type="button" class="form-icon pw-toggle" onclick={() => showLoginPw = !showLoginPw}>
                        {#if showLoginPw}
                            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/><path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                        {:else}
                            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                        {/if}
                    </button>
                </div>

                <div class="form-foot">
                    <button type="submit" class="butn-arrow2">
                        <span class="btn-text">Sign in</span>
                        <span class="arrow-wrap">
                            <span class="arrow-inner">
                                <span class="arr"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg></span>
                                <span class="arr"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg></span>
                            </span>
                        </span>
                    </button>

                </div>

            </form>
        </div>
        {/if}

        <!-- register panel -->
        {#if activeTab === 'register'}
        <div class="auth-panel active">
            <form onsubmit={handleRegisterSubmit} novalidate>

                <div class="form-row">
                    <div class="form-group" class:has-error={regErrors.first}>
                        <div class="form-icon">
                            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
                        </div>
                        <input type="text" placeholder="First name" bind:value={regFirst}>
                        {#if regErrors.first}<span class="field-error">{regErrors.first}</span>{/if}
                    </div>
                    <div class="form-group" class:has-error={regErrors.last}>
                        <div class="form-icon">
                            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
                        </div>
                        <input type="text" placeholder="Last name" bind:value={regLast}>
                        {#if regErrors.last}<span class="field-error">{regErrors.last}</span>{/if}
                    </div>
                </div>

                <div class="form-group" class:has-error={regErrors.email}>
                    <div class="form-icon">
                        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="16" rx="3"/><polyline points="2,4 12,13 22,4"/></svg>
                    </div>
                    <input type="email" placeholder="Email address" bind:value={regEmail}>
                    {#if regErrors.email}<span class="field-error">{regErrors.email}</span>{/if}
                </div>

                <div class="form-group" class:has-error={regErrors.password}>
                    <div class="form-icon">
                        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="11" width="14" height="11" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>
                    </div>
                    <input type={showRegPw ? 'text' : 'password'} placeholder="Create password" bind:value={regPassword}>
                    {#if regErrors.password}<span class="field-error">{regErrors.password}</span>{/if}
                    <button type="button" class="form-icon pw-toggle" onclick={() => showRegPw = !showRegPw}>
                        {#if showRegPw}
                            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/><path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                        {:else}
                            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                        {/if}
                    </button>
                </div>

                <div class="form-foot">
                    <button type="submit" class="butn-arrow2">
                        <span class="btn-text">Create account</span>
                        <span class="arrow-wrap">
                            <span class="arrow-inner">
                                <span class="arr"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg></span>
                                <span class="arr"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg></span>
                            </span>
                        </span>
                    </button>
                </div>

            </form>
        </div>
        {/if}

    </div>

</div>

<style>
   .bg-marq {
        position: fixed;
        inset: 0;
        display: flex;
        gap: 16px;
        overflow: hidden;
        z-index: 0;
    }
    .bg-marq::after {
        content: "";
        position: absolute;
        inset: 0;
        background: linear-gradient(
            to bottom,
            #0f2454 0%,
            rgba(15,36,84,0.92) 12%,
            rgba(15,36,84,0.88) 50%,
            rgba(15,36,84,0.92) 88%,
            #0f2454 100%
        );
        z-index: 1;
    }
    .bg-marq::before {
        content: "";
        position: absolute;
        inset: 0;
        background-image: url("/images/pattern-bg.png");
        background-size: cover;
        background-position: center;
        opacity: 0.25;
        z-index: 2;
        pointer-events: none;
    }
    .bg-col {
        flex: 1;
        overflow: hidden;
        display: flex;
        flex-direction: column;
    }
    .bg-col .box {
        display: flex;
        flex-direction: column;
        gap: 12px;
        animation: scrollUp 55s linear infinite;
    }
    .bg-col.rev .box { animation-direction: reverse; }
    .bg-col .box:last-child { margin-top: 12px; }
    .bg-col .simg {
        width: 100%;
        height: 220px;
        border-radius: 24px;
        overflow: hidden;
        flex-shrink: 0;
    }
    .bg-col .simg img { width: 100%; height: 100%; object-fit: cover; }
    @keyframes scrollUp {
        0%   { transform: translateY(0); }
        100% { transform: translateY(-50%); }
    }

    .deco { position: fixed; pointer-events: none; z-index: 3; }
    .deco img { width: 100%; height: auto; }
    .star1 { top: 10%; left: 6%;  width: 36px;  animation: decoStar  3s  ease-in-out infinite; }
    .star2 { top: 35%; right: 1%; width: 180px; animation: decoPlane 5s  ease-in-out infinite; }
    .star3 { bottom: 6%;  left: 42%; width: 150px; animation: decoFloat 6s  ease-in-out infinite; }
    .star4 { bottom: 20%; left: 5%;  width: 64px;  animation: decoSpin  14s linear    infinite; }
    @keyframes decoStar  { 0%,100%{ transform:scale(.2); opacity:.5 } 50%{ transform:scale(1); opacity:1 } }
    @keyframes decoPlane { 0%,100%{ transform:translateX(0) } 50%{ transform:translateX(-24px) } }
    @keyframes decoFloat { 0%,100%{ transform:translateY(0) scale(.88) } 50%{ transform:translateY(-16px) scale(1) } }
    @keyframes decoSpin  { from{ transform:rotate(0deg) } to{ transform:rotate(360deg) } }

    .page-wrap {
        position: relative;
        z-index: 4;
        min-height: 100vh;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 60px 20px;
    }

    .brand { margin-bottom: 40px; text-align: center; }
    .brand-label {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        font-family: var(--font-secondary);
        font-size: 13px;
        font-weight: 500;
        color: var(--clr-primary);
        text-transform: uppercase;
        letter-spacing: 6px;
        margin-bottom: 8px;
    }
    .brand-label span { display: block; width: 28px; height: 1px; background: var(--clr-primary); }
    .brand h2 {
        font-family: var(--font-secondary);
        font-size: 56px;
        font-weight: 500;
        color: var(--clr-white);
        line-height: 1em;
        letter-spacing: -2px;
        text-transform: uppercase;
        margin: 0;
    }
    .brand h2 i {
        color: var(--clr-primary);
        font-style: normal;
        font-weight: 400;
        text-transform: lowercase;
        font-size: 28px;
    }
    .brand p { color: rgba(255,255,255,0.55); margin-top: 8px; font-size: 16px; }

    .auth-card {
        width: 100%;
        max-width: 520px;
        background: rgba(10,22,60,0.72);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 24px;
        padding: 44px 40px;
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        box-shadow: 0 24px 80px rgba(0,0,0,0.45);
    }

     .auth-tabs {
        display: flex;
        margin-bottom: 32px;
        border-bottom: 1px solid rgba(255,255,255,0.1);
    }
    .auth-tabs button {
        flex: 1;
        background: none;
        border: none;
        cursor: pointer;
        padding: 0 0 13px;
        font-family: var(--font-secondary);
        font-size: 16px;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 3px;
        color: rgba(255,255,255,0.3);
        border-bottom: 2px solid transparent;
        margin-bottom: -1px;
        transition: color 0.2s, border-color 0.2s;
    }
    .auth-tabs button.active { color: var(--clr-white); border-bottom-color: var(--clr-primary); }

    .auth-panel { display: block; }

    .form-group { position: relative; margin-bottom: 14px; }
    .field-error {
        display: block;
        color: #ff7979;
        font-size: 13px;
        padding: 5px 0 0 22px;
        line-height: 1.4;
    }
    .form-group.has-error input {
        border-color: rgba(255, 121, 121, 0.6);
        background: rgba(255, 121, 121, 0.05);
    }
    .form-group.has-error input:focus {
        border-color: #ff7979;
    }
    .form-icon {
        position: absolute;
        top: 50%;
        transform: translateY(-50%);
        left: 22px;
        pointer-events: none;
        color: var(--clr-primary);
        z-index: 1;
        display: flex;
        align-items: center;
        background: none;
        border: none;
        padding: 0;
    }
    .pw-toggle {
        left: auto;
        right: 20px;
        cursor: pointer;
        pointer-events: all;
    }
    .form-group input {
        width: 100%;
        display: block;
        padding: 16px 20px 16px 52px;
        background: rgba(255,255,255,0.05);
        border: 1px solid rgba(255,255,255,0.12);
        border-radius: 40px;
        color: var(--clr-white);
        font-family: var(--font-primary);
        font-size: 16px;
        line-height: 1.5;
        transition: border-color 0.25s, background 0.25s;
        outline: none;
    }
    .form-group input::placeholder { color: rgba(255,255,255,0.28); }
    .form-group input:hover,
    .form-group input:focus {
        border-color: var(--clr-primary);
        background: rgba(255,255,255,0.07);
    }
    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 0 14px; }

    .form-foot {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 16px;
        flex-wrap: wrap;
        margin-top: 10px;
    }
    .form-link { font-size: 15px; color: rgba(255,255,255,0.4); transition: color 0.2s; text-decoration: none; }
    .form-link:hover { color: var(--clr-primary); }

    .butn-arrow2 {
        height: 55px;
        padding: 0 10px 0 25px;
        display: inline-flex !important;
        align-items: center;
        gap: 15px;
        background: var(--clr-white);
        border: none;
        cursor: pointer;
        border-radius: 50px;
        font-family: var(--font-primary);
        transition: background 0.25s;
    }
    .butn-arrow2 .btn-text {
        font-size: 17px;
        font-weight: 400;
        color: var(--clr-heading);
        line-height: 1;
        white-space: nowrap;
    }
    .butn-arrow2 .arrow-wrap {
        width: 38px;
        height: 38px;
        border-radius: 50%;
        background: var(--clr-primary);
        flex-shrink: 0;
        position: relative;
        overflow: hidden;
    }
    .butn-arrow2 .arrow-wrap .arrow-inner { position: absolute; inset: 0; }
    .butn-arrow2 .arrow-wrap .arrow-inner .arr {
        position: absolute;
        inset: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: transform 0.3s ease;
    }
    .butn-arrow2 .arrow-wrap .arrow-inner .arr:first-child { transform: translateY(-100%); }
    .butn-arrow2 .arrow-wrap .arrow-inner .arr:last-child  { transform: translateY(0); }
    .butn-arrow2:hover .arrow-wrap .arrow-inner .arr:first-child { transform: translateY(0); }
    .butn-arrow2:hover .arrow-wrap .arrow-inner .arr:last-child  { transform: translateY(100%); }

   @media (max-width: 600px) {
        .auth-card { padding: 32px 22px; }
        .brand h2  { font-size: 40px; }
        .form-row  { grid-template-columns: 1fr; gap: 0; }
        .deco, .bg-marq { display: none; }
    }
</style>
