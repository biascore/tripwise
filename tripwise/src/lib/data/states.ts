import { locations } from './locations';

export interface StateInfo {
    code: string;
    name: string;
    image: string;
    tourCount: string;
}

const countByState: Record<string, number> = {};
for (const loc of locations) {
    countByState[loc.state] = (countByState[loc.state] ?? 0) + 1;
}

export const STATES: Record<string, StateInfo> = {
    kl: { code: 'kl', name: 'Kerala',                      image: '/images/dest-a.jpg', tourCount: String(countByState['kl'] ?? 0) },
    rj: { code: 'rj', name: 'Rajasthan',                   image: '/images/dest-d.jpg', tourCount: String(countByState['rj'] ?? 0) },
    od: { code: 'od', name: 'Odisha',                      image: '/images/dest-c.jpg', tourCount: String(countByState['od'] ?? 0) },
    hp: { code: 'hp', name: 'Himachal Pradesh',            image: '/images/dest-e.jpg', tourCount: String(countByState['hp'] ?? 0) },
    wb: { code: 'wb', name: 'West Bengal',                 image: '/images/dest-b.jpg', tourCount: String(countByState['wb'] ?? 0) },
    an: { code: 'an', name: 'Andaman and Nicobar Islands', image: '/images/dest-f.jpg', tourCount: String(countByState['an'] ?? 0) },
};

export const STATE_LIST = Object.values(STATES);
