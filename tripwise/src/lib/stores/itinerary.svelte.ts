import type { Location } from '#lib/data/locations';

export interface ItineraryStop {
    location: Location;
    reason: string;
    detail?: string;
    score: number;
    day: number;
    day_label?: string;
    arrive?: string;
    depart?: string;
    travel_km?: number;
    travel_min?: number;
    warning?: string;
}

export interface Itinerary {
    stateCode: string;
    query: string;
    stops: ItineraryStop[];
    total_distance_km?: number;
    total_travel_hrs?: number;
    start_date?: string;
}

let current = $state<Itinerary | null>(null);

function recalcDays() {
    if (!current) return;
    let day = 1;
    let hours = 0;
    for (const stop of current.stops) {
        if (hours + stop.location.average_duration > 10) { day++; hours = 0; }
        stop.day = day;
        hours += stop.location.average_duration;
    }
}

export function getItinerary(): Itinerary | null {
    return current;
}

export function setItinerary(it: Itinerary | null) {
    current = it;
}

export function addStop(location: Location) {
    if (!current) {
        current = { stateCode: location.state, query: '', stops: [] };
    }
    if (current.stops.some(s => s.location.name === location.name && s.location.state === location.state)) return;
    current.stops = [...current.stops, { location, reason: 'manually added', score: 0, day: 0 }];
    recalcDays();
}

export function removeStop(index: number) {
    if (!current) return;
    current.stops = current.stops.filter((_, i) => i !== index);
    if (current.stops.length === 0) { current = null; }
    else { recalcDays(); }
}

export function moveStop(from: number, to: number) {
    if (!current || from === to) return;
    const stops = [...current.stops];
    const [moved] = stops.splice(from, 1);
    stops.splice(to, 0, moved);
    current.stops = stops;
    recalcDays();
}

export function isInItinerary(location: Location): boolean {
    if (!current) return false;
    return current.stops.some(s => s.location.name === location.name && s.location.state === location.state);
}

export function clearItinerary() {
    current = null;
}
