// The UI style rules for CSS (decisions Q8, Q16, Q24, Q28). SkellyCam holds this file in @skellycam/style (ADR-8YD2).
// Each app config imports it as '@skellycam/style/stylelint.config.mjs'.
// Core Stylelint rules only, so that no plugin is needed.
// tools/check_ui_style.py holds the ratchet for the whole tree. Until the cleanup pass ends,
// Stylelint reports warnings only. Then change defaultSeverity to 'error' (decision Q13).

const TYPE_SCALE = '(11|12|13|14|16|20)px';
const CORNER_SCALE = '(1|2|4|6|8|12|999)px';  // 1 and 2: the marks of Pooya's checkbox

export default {
  defaultSeverity: 'warning',
  ignoreFiles: ['dist/**', 'node_modules/**'],
  rules: {
    // Colours come from the tokens of color.css.
    'color-no-hex': true,
    'color-named': 'never',
    'function-disallowed-list': ['rgb', 'rgba', 'hsl', 'hsla'],
    // Layers use a z-index token. Sizes use the scale.
    'declaration-property-value-disallowed-list': {
      'z-index': ['/^-?\\d+$/'],
      'font-size': [`/^(?!${TYPE_SCALE}$)\\d+(\\.\\d+)?px$/`],
      'border-radius': [`/^(?!${CORNER_SCALE}$)\\d+(\\.\\d+)?px$/`],
      'font-weight': ['/^(?!(400|500|600|700)$)\\d+$/'],
    },
    // Pooya's naming: kebab-case classes and tokens.
    'selector-class-pattern': ['^[a-z0-9]+(-[a-z0-9]+)*$', {resolveNestedSelectors: true}],
    'custom-property-pattern': '^[a-z0-9]+(-[a-z0-9]+)*$',
    // No tokens or styles with !important outside the utility classes of components.css.
    'declaration-no-important': true,
  },
  overrides: [
    {
      // Only color.css defines colour values and z-index values. The glob finds the file of this package from
      // each app (packages/style/ in SkellyCam, node_modules/@skellycam/style/ in a host).
      files: ['**/style/styles/color.css'],
      rules: {
        'color-no-hex': null,
        'function-disallowed-list': null,
        'declaration-property-value-disallowed-list': null,
      },
    },
    {
      // The utility classes of Pooya's kit use !important on purpose (.z-110i and others).
      files: ['**/style/styles/components.css'],
      rules: {'declaration-no-important': null},
    },
  ],
};
