import {StyleSheet} from 'react-native';

export const colors = {
  background: '#090A0D',
  surface: '#111319',
  surfaceRaised: '#181B23',
  border: '#292D38',
  red: '#FF3545',
  redSoft: '#8D2632',
  text: '#F2F3F6',
  muted: '#9298A6',
  green: '#62D6A0',
};

export const radius = {
  sm: 10,
  md: 14,
  lg: 20,
  pill: 999,
};

export const common = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: colors.background,
  },
  muted: {
    color: colors.muted,
  },
});
