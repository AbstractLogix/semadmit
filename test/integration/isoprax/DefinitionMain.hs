module Main (main) where

import Data.Char (chr)
import qualified Data.Map.Strict as Map
import Data.Ratio ((%))
import Data.Text (Text)
import qualified Data.Text as Text
import Pack.Isoprax.DefinitionCompatibility
import Text.Read (readMaybe)

type ScalarText = [Int]

type ThresholdInput =
  (ScalarText, ScalarText, Maybe (Either ScalarText Integer), Maybe Integer, ScalarText, ScalarText)

type DefinitionInput =
  ( ScalarText
  , ScalarText
  , (ScalarText, [(ScalarText, ScalarText)], ScalarText)
  , (Maybe Integer, ScalarText, ScalarText, ScalarText)
  , [ThresholdInput]
  , Maybe ScalarText
  )

toText :: ScalarText -> Text
toText = Text.pack . map chr

fromUnits :: Integer -> Decimal
fromUnits units = Decimal Text.empty (units % (10 ^ (12 :: Int)))

threshold :: ThresholdInput -> Threshold
threshold (metric, operator, value, sustain, unit, raw) =
  Threshold (toText metric) (toText operator) decoded (fromUnits <$> sustain) (toText unit) (toText raw)
  where
    decoded = case value of
      Nothing -> UnknownThresholdValue
      Just (Left content) -> TextThresholdValue (toText content)
      Just (Right units) -> DecimalThresholdValue (fromUnits units)

definition :: DefinitionInput -> OutcomeDefinition
definition (identifier, event, (kind, parameters, processRaw), (duration, unit, anchor, windowRaw), rows, description) =
  OutcomeDefinition (toText identifier) (toText event) process window (map threshold rows) (toText <$> description)
  where
    process = ObservationProcess (toText kind) (Map.fromList [(toText key, toText value) | (key, value) <- parameters]) (toText processRaw)
    window = DefinitionWindow (fromUnits <$> duration) (toText unit) (toText anchor) (toText windowRaw)

statusCode :: Compatibility -> Int
statusCode Compatible = 0
statusCode Incompatible = 1
statusCode Incomplete = 2

mismatchCode :: DefinitionMismatch -> Int
mismatchCode EventMismatch = 0
mismatchCode ProcessMismatch = 1
mismatchCode WindowMismatch = 2
mismatchCode ThresholdsMismatch = 3

main :: IO ()
main = getContents >>= mapM_ check . lines
  where
    check line = case readMaybe line :: Maybe (DefinitionInput, DefinitionInput) of
      Nothing -> fail "expected a pair of validated definition inputs"
      Just (left, right) -> do
        let result = compareDefinitionPair (definition left) (definition right)
        print (statusCode (comparisonStatus result), map mismatchCode (knownMismatches result), length (leftUnknowns result), length (rightUnknowns result))
