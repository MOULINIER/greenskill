import moment from 'moment';
import _ from 'lodash';

export function scheduleLabel(surfSessions, date) {
  const title = moment.utc(date).format('DD/MM/YYYY');
  const spots = _.uniq(surfSessions.map(session => session.spot));
  return { title, spots };
}
