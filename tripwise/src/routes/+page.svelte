<svelte:head>
    <title>Tripwise AI</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/bootstrap/5.2.0/css/bootstrap-grid.min.css">
</svelte:head>

<header class="full-height valign">
    <div class="background bg-img" style="background-image: url('/images/pattern-bg.png');"></div>

    <div class="container">
        <div class="row">
            <!-- left side text -->
            <div class="col-lg-5 valign">
                <div class="cont">
                    <h6>Tripwise AI</h6>
                    <h2><span>Discover the world <i>with our guide.</i></span></h2>
                    <p>Turn your dream destinations into reality with our expert guidance. From hidden gems to iconic landmarks, we create unforgettable journeys just for you.</p>
                    <a href="/auth" class="butn-arrow2">
                        <span class="btn-text">Login or Register</span>
                        <span class="arrow-wrap">
                            <span class="arrow-inner">
                                <i class="fa-solid fa-arrow-right"></i>
                                <i class="fa-solid fa-arrow-right"></i>
                            </span>
                        </span>
                    </a>
                </div>
            </div>

            <!-- right side vertical scrolling image columns -->
            <div class="col-lg-6 offset-lg-1">
                <div class="flex main-marq">

                    <!-- column 1 (scrolls up) -->
                    <div class="slide-vertical st1 mr-20">
                        <div class="box">
                            <div class="img"><img src="/images/a1.jpg" alt=""></div>
                            <div class="img"><img src="/images/a2.jpg" alt=""></div>
                            <div class="img"><img src="/images/a3.jpg" alt=""></div>
                            <div class="img"><img src="/images/a4.jpg" alt=""></div>
                        </div>
                        <div class="box">
                            <div class="img"><img src="/images/a1.jpg" alt=""></div>
                            <div class="img"><img src="/images/a2.jpg" alt=""></div>
                            <div class="img"><img src="/images/a3.jpg" alt=""></div>
                            <div class="img"><img src="/images/a4.jpg" alt=""></div>
                        </div>
                    </div>

                    <!-- column 2 (scrolls down / reversed) -->
                    <div class="slide-vertical st2">
                        <div class="box">
                            <div class="img"><img src="/images/a.jpg" alt=""></div>
                            <div class="img"><img src="/images/c.jpg" alt=""></div>
                            <div class="img"><img src="/images/e.jpg" alt=""></div>
                            <div class="img"><img src="/images/f.jpg" alt=""></div>
                        </div>
                        <div class="box">
                            <div class="img"><img src="/images/a.jpg" alt=""></div>
                            <div class="img"><img src="/images/c.jpg" alt=""></div>
                            <div class="img"><img src="/images/e.jpg" alt=""></div>
                            <div class="img"><img src="/images/f.jpg" alt=""></div>
                        </div>
                    </div>

                    <!-- column 3 (scrolls up) -->
                    <div class="slide-vertical st3 ml-20">
                        <div class="box">
                            <div class="img"><img src="/images/1.jpg" alt=""></div>
                            <div class="img"><img src="/images/2.jpg" alt=""></div>
                            <div class="img"><img src="/images/3.jpg" alt=""></div>
                            <div class="img"><img src="/images/4.jpg" alt=""></div>
                        </div>
                        <div class="box">
                            <div class="img"><img src="/images/1.jpg" alt=""></div>
                            <div class="img"><img src="/images/2.jpg" alt=""></div>
                            <div class="img"><img src="/images/3.jpg" alt=""></div>
                            <div class="img"><img src="/images/4.jpg" alt=""></div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- random floating things -->
    <div class="star1"><img src="/images/star.png" alt=""></div>
    <div class="star2"><img src="/images/flight-down.png" alt=""></div>
    <div class="star3"><img src="/images/flight-up.png" alt=""></div>
    <div class="star4"><img src="/images/compass.png" alt=""></div>
</header>

<style>
    /* header */
    header.full-height {
        position: relative;
        min-height: 100vh;
        overflow: hidden;
    }
    header .background {
        position: absolute;
        top: 0; left: 0;
        width: 100%; height: 100%;
        pointer-events: none;
        background-color: var(--clr-bg-dark);
    }
    header h6 {
        color: var(--clr-primary) !important;
        font-family: var(--font-secondary);
        font-weight: var(--fw-medium);
        font-size: 15px;
        display: inline-flex;
        align-items: center;
        text-transform: uppercase;
        letter-spacing: 6px;
    }
    header h2 {
        font-family: var(--font-secondary);
        font-size: 90px;
        line-height: 1em;
        font-weight: var(--fw-medium);
        color: var(--clr-white);
        margin-bottom: 5px;
        letter-spacing: -2px;
        text-transform: uppercase;
    }
    header h2 i {
        color: var(--clr-primary);
        font-style: normal;
        font-weight: var(--fw-regular);
        text-transform: lowercase;
        font-size: 45px;
    }
    header p {
        color: rgba(255,255,255,0.5);
        margin-bottom: 30px;
    }
    header .container {
        position: relative;
        z-index: 2;
    }

    /* image marquee columns */
    header .main-marq {
        position: relative;
        padding: 0;
    }
    header .main-marq::after {
        content: "";
        position: absolute;
        width: 100%; height: 100%;
        left: 0; top: 0;
        background: linear-gradient(to top, #0f2454, rgba(255,255,255,0) 80px, rgba(255,255,255,0) calc(100% - 80px), #0f2454);
        pointer-events: none;
        z-index: 1;
    }

    /* random floating things */
    header .star1 {
        position: absolute;
        top: 15%; left: 10%;
        width: 40px; z-index: 2;
        animation: durustar1 3s infinite ease-in-out;
    }
    header .star2 {
        position: absolute;
        top: 40%; right: 0;
        width: 240px; z-index: 2;
        animation: duru-plane-float 4s ease-in-out infinite;
    }
    header .star3 {
        position: absolute;
        bottom: -2%; left: 40%;
        width: 180px; z-index: 2;
        animation: durustar3 6s infinite ease-in-out;
    }
    header .star4 {
        position: absolute;
        top: 35%; left: 45%;
        width: 74px; height: 80px;
        z-index: 0;
        animation: duru-compass-spin 12s linear infinite;
    }

    @keyframes durustar1 {
        0%   { scale: 0.2; }
        50%  { scale: 1; }
        100% { scale: 0.2; }
    }
    @keyframes durustar3 {
        0%   { transform: translateY(0px) scale(0.8); }
        50%  { transform: translateY(-20px) scale(1); }
        100% { transform: translateY(0px) scale(0.8); }
    }
    @keyframes duru-plane-float {
        0%, 100% { transform: translateX(0); }
        50%       { transform: translateX(-30px); }
    }
    @keyframes duru-compass-spin {
        from { transform: rotate(0deg); }
        to   { transform: rotate(360deg); }
    }

    @media (max-width: 991px) {
        header h2 { font-size: 60px; }
        header .main-marq,
        header .star1,
        header .star2,
        header .star3,
        header .star4 { display: none; }
    }

    /* vertical sliding column */
    .slide-vertical {
        overflow: hidden;
        width: 30%;
        height: 100vh;
        margin: 0 auto;
        position: relative;
    }
    .slide-vertical.st2 {
        width: 40%;
    }
    .slide-vertical.st2 .img {
        display: block;
        width: 100%;
        height: 400px;
        border-radius: 100px;
    }
    .slide-vertical:hover .box {
        animation-play-state: paused !important;
    }
    .slide-vertical .box {
        position: relative;
        animation: slide-vertical 50s linear infinite;
    }
    .slide-vertical.st2 .box {
        animation-direction: reverse;
    }
    .slide-vertical .img {
        display: block;
        width: 100%;
        height: 300px;
        margin: 15px 0;
        border-radius: 50px;
        overflow: hidden;
    }
    .slide-vertical .img img {
        width: 100%;
        height: 100%;
        object-fit: cover;
        object-position: center;
    }
    @keyframes slide-vertical {
        0%   { transform: translateY(0%); }
        100% { transform: translateY(-50%); }
    }

    /* view button */
    .butn-arrow2,
    .butn-arrow2 * { box-sizing: border-box; }
    .butn-arrow2 {
        height: 55px;
        padding: 0 10px 0 25px;
        display: inline-flex !important;
        align-items: center;
        gap: 15px;
        background: var(--clr-white);
        border-radius: 50px;
        text-decoration: none;
        transition: background .3s ease;
    }
    .butn-arrow2 span.btn-text {
        font-size: var(--fs-body);
        font-weight: var(--fw-regular);
        color: var(--clr-heading) !important;
        line-height: 1;
        white-space: nowrap;
    }
    .butn-arrow2 .arrow-wrap {
        width: 38px; height: 38px;
        border-radius: 50%;
        background: var(--clr-bg-turkuaz);
        flex-shrink: 0;
        position: relative;
        overflow: hidden;
    }
    .butn-arrow2 .arrow-wrap .arrow-inner {
        position: absolute;
        inset: 0;
    }
    .butn-arrow2 .arrow-wrap .arrow-inner i {
        position: absolute;
        inset: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 12px;
        color: var(--clr-white);
        transition: transform .35s ease;
    }
    .butn-arrow2 .arrow-wrap .arrow-inner i:first-child  { transform: translateY(-100%); }
    .butn-arrow2 .arrow-wrap .arrow-inner i:last-child   { transform: translateY(0); }
    .butn-arrow2:hover .arrow-wrap .arrow-inner i:first-child { transform: translateY(0); }
    .butn-arrow2:hover .arrow-wrap .arrow-inner i:last-child  { transform: translateY(100%); }
</style>
