module Pack.Isoprax.DefinitionCompatibility
  ( Decimal (..)
  , DefinitionWindow (..)
  , ObservationProcess (..)
  , OutcomeDefinition (..)
  , Threshold (..)
  , ThresholdValue (..)
  , SemanticThresholdValue (..)
  , ThresholdSemanticKey (..)
  , DefinitionSemanticKey (..)
  , thresholdSemanticKey
  , definitionSemanticKey
  , DefinitionMismatch (..)
  , UnknownField (..)
  , DefinitionComparison (..)
  , Compatibility (..)
  , compareDefinitionPair
  , comparisonStatus
  )
where

import Data.List (sortOn)
import Data.Map.Strict (Map)
import qualified Data.Map.Strict as Map
import qualified Data.Set as Set
import Data.Text (Text)
import Pack.Isoprax.TextNormalization (asciiLowerTrim, asciiTrim)

data Decimal = Decimal
  { decimalText :: Text
  , decimalValue :: Rational
  }
  deriving (Show)

instance Eq Decimal where
  left == right = decimalValue left == decimalValue right

instance Ord Decimal where
  compare left right = compare (decimalValue left) (decimalValue right)

data ThresholdValue
  = UnknownThresholdValue
  | TextThresholdValue Text
  | DecimalThresholdValue Decimal
  deriving (Eq, Show)

data ObservationProcess = ObservationProcess
  { observationProcessKind :: Text
  , observationProcessParameters :: Map Text Text
  , observationProcessRaw :: Text
  }
  deriving (Eq, Show)

data DefinitionWindow = DefinitionWindow
  { definitionWindowDuration :: Maybe Decimal
  , definitionWindowUnit :: Text
  , definitionWindowAnchor :: Text
  , definitionWindowRaw :: Text
  }
  deriving (Eq, Show)

data Threshold = Threshold
  { thresholdMetric :: Text
  , thresholdOperator :: Text
  , thresholdValue :: ThresholdValue
  , thresholdSustain :: Maybe Decimal
  , thresholdSustainUnit :: Text
  , thresholdRaw :: Text
  }
  deriving (Eq, Show)

data OutcomeDefinition = OutcomeDefinition
  { definitionId :: Text
  , definitionEvent :: Text
  , definitionObservationProcess :: ObservationProcess
  , definitionWindow :: DefinitionWindow
  , definitionThresholds :: [Threshold]
  , definitionDescription :: Maybe Text
  }
  deriving (Eq, Show)

data SemanticThresholdValue
  = SemanticUnknown
  | SemanticText Text
  | SemanticDecimal Rational
  deriving (Eq, Ord, Show)

data ThresholdSemanticKey = ThresholdSemanticKey
  { semanticThresholdMetric :: Text
  , semanticThresholdOperator :: Text
  , semanticThresholdValue :: SemanticThresholdValue
  , semanticThresholdSustain :: Maybe Rational
  , semanticThresholdSustainUnit :: Text
  }
  deriving (Eq, Ord, Show)

data DefinitionSemanticKey = DefinitionSemanticKey
  { semanticEvent :: Text
  , semanticProcessKind :: Text
  , semanticProcessParameters :: [(Text, Text)]
  , semanticProcessRaw :: Text
  , semanticWindowDuration :: Maybe Rational
  , semanticWindowUnit :: Text
  , semanticWindowAnchor :: Text
  , semanticThresholds :: [ThresholdSemanticKey]
  }
  deriving (Eq, Ord, Show)

thresholdSemanticKey :: Threshold -> ThresholdSemanticKey
thresholdSemanticKey threshold =
  ThresholdSemanticKey
    { semanticThresholdMetric = asciiLowerTrim (thresholdMetric threshold)
    , semanticThresholdOperator = asciiTrim (thresholdOperator threshold)
    , semanticThresholdValue = case thresholdValue threshold of
        UnknownThresholdValue -> SemanticUnknown
        TextThresholdValue value -> SemanticText value
        DecimalThresholdValue decimal -> SemanticDecimal (decimalValue decimal)
    , semanticThresholdSustain = decimalValue <$> thresholdSustain threshold
    , semanticThresholdSustainUnit = asciiLowerTrim (thresholdSustainUnit threshold)
    }

definitionSemanticKey :: OutcomeDefinition -> DefinitionSemanticKey
definitionSemanticKey definition =
  DefinitionSemanticKey
    { semanticEvent = asciiLowerTrim (definitionEvent definition)
    , semanticProcessKind = asciiLowerTrim (observationProcessKind process)
    , semanticProcessParameters = Map.toAscList (observationProcessParameters process)
    , semanticProcessRaw = asciiLowerTrim (observationProcessRaw process)
    , semanticWindowDuration = decimalValue <$> definitionWindowDuration window
    , semanticWindowUnit = asciiLowerTrim (definitionWindowUnit window)
    , semanticWindowAnchor = asciiLowerTrim (definitionWindowAnchor window)
    , semanticThresholds = sortOn id (map thresholdSemanticKey (definitionThresholds definition))
    }
  where
    process = definitionObservationProcess definition
    window = definitionWindow definition

data DefinitionMismatch = EventMismatch | ProcessMismatch | WindowMismatch | ThresholdsMismatch
  deriving (Eq, Show)

data UnknownField = UnknownDuration | UnknownThreshold Int
  deriving (Eq, Show)

data DefinitionComparison = DefinitionComparison
  { knownMismatches :: [DefinitionMismatch]
  , leftUnknowns :: [UnknownField]
  , rightUnknowns :: [UnknownField]
  }
  deriving (Eq, Show)

data Compatibility = Compatible | Incompatible | Incomplete
  deriving (Eq, Show)

compareDefinitionPair :: OutcomeDefinition -> OutcomeDefinition -> DefinitionComparison
compareDefinitionPair left right =
  DefinitionComparison mismatches (unknownFields left) (unknownFields right)
  where
    leftKey = definitionSemanticKey left
    rightKey = definitionSemanticKey right
    mismatches =
      [EventMismatch | semanticEvent leftKey /= semanticEvent rightKey]
        <> [ ProcessMismatch
           | (semanticProcessKind leftKey, semanticProcessParameters leftKey, semanticProcessRaw leftKey)
               /= (semanticProcessKind rightKey, semanticProcessParameters rightKey, semanticProcessRaw rightKey)
           ]
        <> [ WindowMismatch
           | semanticWindowUnit leftKey /= semanticWindowUnit rightKey
               || semanticWindowAnchor leftKey /= semanticWindowAnchor rightKey
               || knownDurationMismatch (semanticWindowDuration leftKey) (semanticWindowDuration rightKey)
           ]
        <> [ ThresholdsMismatch
           | knownThresholdMismatch (semanticThresholds leftKey) (semanticThresholds rightKey)
           ]

comparisonStatus :: DefinitionComparison -> Compatibility
comparisonStatus comparison
  | not (null (knownMismatches comparison)) = Incompatible
  | not (null (leftUnknowns comparison) && null (rightUnknowns comparison)) = Incomplete
  | otherwise = Compatible

unknownFields :: OutcomeDefinition -> [UnknownField]
unknownFields definition =
  [UnknownDuration | definitionWindowDuration (definitionWindow definition) == Nothing]
    <> [ UnknownThreshold index
       | (index, threshold) <- zip [0 ..] (definitionThresholds definition)
       , thresholdValue threshold == UnknownThresholdValue
       ]

knownDurationMismatch :: Maybe Rational -> Maybe Rational -> Bool
knownDurationMismatch (Just left) (Just right) = left /= right
knownDurationMismatch _ _ = False

type ThresholdBase = (Text, Text, Maybe Rational, Text)

knownThresholdMismatch :: [ThresholdSemanticKey] -> [ThresholdSemanticKey] -> Bool
knownThresholdMismatch left right = any mismatch (Set.toList allBases)
  where
    leftGroups = groupThresholds left
    rightGroups = groupThresholds right
    allBases = Set.union (Map.keysSet leftGroups) (Map.keysSet rightGroups)
    mismatch base =
      let leftValues = Map.findWithDefault [] base leftGroups
          rightValues = Map.findWithDefault [] base rightGroups
          leftKnown = valueCounts leftValues
          rightKnown = valueCounts rightValues
          allKnownValues = Set.union (Map.keysSet leftKnown) (Map.keysSet rightKnown)
          leftUnknown = length (filter (== SemanticUnknown) leftValues)
          rightUnknown = length (filter (== SemanticUnknown) rightValues)
          requiredLeft = sum [max 0 (count rightKnown value - count leftKnown value) | value <- Set.toList allKnownValues]
          requiredRight = sum [max 0 (count leftKnown value - count rightKnown value) | value <- Set.toList allKnownValues]
       in length leftValues /= length rightValues || requiredLeft > leftUnknown || requiredRight > rightUnknown
    count counts value = Map.findWithDefault 0 value counts

groupThresholds :: [ThresholdSemanticKey] -> Map ThresholdBase [SemanticThresholdValue]
groupThresholds = Map.fromListWith (<>) . map toGroup
  where
    toGroup threshold =
      ( ( semanticThresholdMetric threshold
        , semanticThresholdOperator threshold
        , semanticThresholdSustain threshold
        , semanticThresholdSustainUnit threshold
        )
      , [semanticThresholdValue threshold]
      )

valueCounts :: [SemanticThresholdValue] -> Map SemanticThresholdValue Int
valueCounts = Map.fromListWith (+) . map (\value -> (value, 1)) . filter (/= SemanticUnknown)
