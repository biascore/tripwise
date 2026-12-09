import locationsJson from './locations.json';

export interface Location {
    name: string;
    state: string;
    lat: number;
    long: number;
    description: string;
    category: string;
    tags: string;
    average_cost: number;
    average_duration: number;
    opening_time: string;
    closing_time: string;
    days_open: number;
    closed_days?: string[];
    hidden_gem: boolean;
}

export const locations: Location[] = locationsJson as Location[];

export function getLocationsByState(stateCode: string): Location[] {
    return locations.filter(l => l.state === stateCode);
}

export function getLocationBySlug(stateCode: string, slug: string): Location | undefined {
    return locations.find(l => l.state === stateCode && toSlug(l.name) === slug);
}

export function toSlug(name: string): string {
    return name
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/(^-|-$)/g, '');
}

export function getCategoryLabel(cat: string): string {
    const labels: Record<string, string> = {
        heritage: 'Heritage',
        cultural: 'Cultural',
        nature: 'Nature',
        adventure: 'Adventure',
        wildlife: 'Wildlife',
        beach: 'Beach',
        spiritual: 'Spiritual',
    };
    return labels[cat] || cat;
}

export function getCategoryIcon(cat: string): string {
    const icons: Record<string, string> = {
        heritage: 'fa-landmark',
        cultural: 'fa-masks-theater',
        nature: 'fa-leaf',
        adventure: 'fa-mountain-sun',
        wildlife: 'fa-paw',
        beach: 'fa-umbrella-beach',
        spiritual: 'fa-om',
    };
    return icons[cat] || 'fa-location-dot';
}

export function formatDuration(hours: number): string {
    if (hours >= 8) return `${Math.round(hours / 8)} day${hours >= 16 ? 's' : ''}`;
    if (hours >= 1) return `${hours} hr${hours > 1 ? 's' : ''}`;
    return `${Math.round(hours * 60)} min`;
}

export function formatCost(cost: number): string {
    if (cost === 0) return 'Free';
    return `₹${cost.toLocaleString('en-IN')}`;
}
